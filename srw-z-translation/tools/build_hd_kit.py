#!/usr/bin/env python3
"""Assemble and verify the self-contained SRW Z Windows HD installer ZIP.

Game images, extracted game binaries and generated textures are deliberately
excluded.  The output lives in ignored ``local/dist/``; the builder and the
source files are repository-tracked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Sequence

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE = PROJECT / "local" / "dist-d" / "SRW_Z_HD_INSTALLER_D"
DEFAULT_ZIP = PROJECT / "local" / "dist-d" / "SRW_Z_HD_INSTALLER_D.zip"
ROOT_FOLDER = "SRW_Z_HD_INSTALLER_D"

TOOL_FILES = [
    "hash_file.py", "iso9660.py", "srwz_batch.py", "srwz_pipeline.py",
    "srwz_color.py", "srwz_extras.py", "srwz_realesrgan.py", "srwz_final.py",
    "srwz_texture.py", "gs_tables.py", "xbrz.py", "xbrz_wrapper.cpp",
    "THIRD_PARTY_NOTICES.md",
]
KIT_FILES = [
    "INSTALUJ_HD.bat", "choose_iso.ps1", "README_HD.txt", "requirements.txt",
    "WHEELS.md", "bin/libsrwz_xbrz.dll", "bin/PROVENANCE.md",
]
VENDOR_FILES = [
    "vendor/retro-trans/tools/banlz.py",
    "vendor/retro-trans/LICENSE",
    "vendor/retro-trans/PROVENANCE.md",
    "tools/vendor/PCSX2-COPYING.GPLv3",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _copy(source: Path, stage: Path, relative: str) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"required kit input is missing: {source}")
    target = stage / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def build(stage: Path = DEFAULT_STAGE, zip_path: Path = DEFAULT_ZIP) -> dict:
    stage = Path(stage).expanduser().resolve()
    zip_path = Path(zip_path).expanduser().resolve()
    if stage in (Path(stage.anchor), PROJECT, PROJECT.parent):
        raise ValueError(f"refusing to use a repository/root directory as staging: {stage}")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)
    for relative in TOOL_FILES:
        _copy(PROJECT / "tools" / relative, stage, f"tools/{relative}")
    for relative in KIT_FILES:
        _copy(PROJECT / "kit" / relative, stage, relative)
    model_name = "RealESRGAN_ANIME_6B_512x512.onnx"
    model_source = PROJECT / "model" / model_name
    _copy(model_source, stage, f"model/{model_name}")
    if sha256(model_source) != "497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7":
        raise RuntimeError("selected D model SHA-256 mismatch")
    wheels = PROJECT / "kit" / "wheels"
    if not wheels.is_dir():
        raise FileNotFoundError(f"offline wheels directory is missing: {wheels}")
    for source in sorted(path for path in wheels.rglob("*") if path.is_file()):
        _copy(source, stage, f"wheels/{source.relative_to(wheels).as_posix()}")
    checksums = wheels / "SHA256SUMS"
    listed_wheels = set()
    for line in checksums.read_text(encoding="ascii").splitlines():
        expected, name = line.split("  ", 1)
        listed_wheels.add(name)
        wheel = wheels / name
        if not wheel.is_file() or sha256(wheel) != expected:
            raise RuntimeError(f"offline wheel checksum mismatch: {name}")
    actual_wheels = {path.name for path in wheels.glob("*.whl")}
    if listed_wheels != actual_wheels:
        raise RuntimeError("SHA256SUMS does not cover exactly the bundled wheels")
    for relative in VENDOR_FILES:
        _copy(PROJECT / relative, stage, relative)
    xbrz_source = PROJECT / "tools" / "vendor" / "xbrz"
    if not xbrz_source.is_dir():
        raise FileNotFoundError(f"xBRZ sources are missing: {xbrz_source}")
    for source in sorted(xbrz_source.iterdir()):
        if source.is_file():
            _copy(source, stage, f"tools/vendor/xbrz/{source.name}")

    # The BAT and Python entry points must be present in the actual archive,
    # not merely in the repository's kit directory.
    for relative in ("INSTALUJ_HD.bat", "choose_iso.ps1", "tools/srwz_batch.py",
                     "tools/srwz_final.py", "tools/srwz_realesrgan.py",
                     "tools/srwz_extras.py", "model/RealESRGAN_ANIME_6B_512x512.onnx",
                     "bin/libsrwz_xbrz.dll"):
        if not (stage / relative).is_file():
            raise RuntimeError(f"kit assembly omitted {relative}")
    dll = stage / "bin" / "libsrwz_xbrz.dll"
    dll_bytes = dll.read_bytes()
    if dll_bytes[:2] != b"MZ" or b"srwz_xbrz_scale_rgba" not in dll_bytes:
        raise RuntimeError("native xBRZ DLL failed its PE/export sanity check")

    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT.parent, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    files = sorted(path for path in stage.rglob("*") if path.is_file())
    manifest = {
        "name": "SRW Z final local HD texture installer — selected D",
        "source_revision": revision,
        "root_folder": ROOT_FOLDER,
        "files": [
            {"path": path.relative_to(stage).as_posix(), "bytes": path.stat().st_size,
             "sha256": sha256(path)}
            for path in files
        ],
        "excluded": [
            "ISO images", "extracted game binaries", "game screenshots",
            "generated texture packs", "local virtual environments",
        ],
        "runtime_validation": "synthetic D and extracted-kit checks; Windows BAT, real ISO and PCSX2 owner validation required",
        "manifest_self_excluded_from_files_list": True,
    }
    manifest_path = stage / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    files = sorted(path for path in stage.rglob("*") if path.is_file())

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            relative = path.relative_to(stage).as_posix()
            # Fixed metadata makes repeated builds comparable while retaining
            # the exact source bytes (including the BAT's CRLF line endings).
            info = zipfile.ZipInfo(f"{ROOT_FOLDER}/{relative}", date_time=(2026, 12, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
    with zipfile.ZipFile(zip_path) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP CRC verification failed: {bad}")
        expected = {f"{ROOT_FOLDER}/{path.relative_to(stage).as_posix()}": path for path in files}
        if set(archive.namelist()) != set(expected):
            raise RuntimeError("ZIP member list differs from staged kit")
        for name, path in expected.items():
            if archive.read(name) != path.read_bytes():
                raise RuntimeError(f"ZIP read-back differs for {name}")
    return {
        "zip": str(zip_path), "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256(zip_path), "stage": str(stage),
        "file_count": len(files), "source_revision": revision,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path, default=DEFAULT_ZIP)
    args = parser.parse_args(argv)
    try:
        result = build(args.stage, args.output)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
