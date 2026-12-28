"""Build and call the vendored xBRZ implementation without SDL.

The shared library is a build artifact and is written under ignored ``local/``
by default.  No NEAREST fallback is provided: if xBRZ cannot be built or loaded,
the caller receives an error.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import subprocess
import sys
from pathlib import Path
from typing import Sequence

import numpy as np

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TOOLS_DIR.parent
DEFAULT_BUILD_DIR = PROJECT_ROOT / "local" / "build" / "xbrz"
DEFAULT_LIBRARY = DEFAULT_BUILD_DIR / "libsrwz_xbrz.so"


class XbrzError(RuntimeError):
    """The genuine xBRZ library could not be built, loaded, or called."""


def build_library(build_dir: Path = DEFAULT_BUILD_DIR, *, force: bool = False) -> Path:
    """Compile the C++17 xBRZ source and the small RGBA C ABI wrapper."""

    build_dir = Path(build_dir)
    library = build_dir / "libsrwz_xbrz.so"
    stamp = build_dir / "libsrwz_xbrz.so.src-sha256"
    source = TOOLS_DIR / "vendor" / "xbrz" / "xbrz.cpp"
    wrapper = TOOLS_DIR / "xbrz_wrapper.cpp"
    if not source.is_file() or not wrapper.is_file():
        raise XbrzError(f"xBRZ source is missing: {source} or {wrapper}")
    source_hash = hashlib.sha256()
    for path in sorted((TOOLS_DIR / "vendor" / "xbrz").iterdir()):
        if path.is_file():
            source_hash.update(path.name.encode("utf-8"))
            source_hash.update(path.read_bytes())
    source_hash.update(wrapper.read_bytes())
    fingerprint = source_hash.hexdigest()
    if library.exists() and not force and stamp.exists() and stamp.read_text().strip() == fingerprint:
        return library
    build_dir.mkdir(parents=True, exist_ok=True)
    command = [
        "g++", "-std=c++17", "-O3", "-DNDEBUG", "-fPIC", "-shared",
        "-I", str(TOOLS_DIR), str(source), str(wrapper), "-o", str(library),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise XbrzError("g++ is required to build the vendored xBRZ library") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or str(exc)).strip()
        raise XbrzError(f"xBRZ compilation failed:\n{detail}") from exc
    if not library.is_file():
        raise XbrzError(f"compiler did not produce {library}")
    stamp.write_text(fingerprint + "\n", encoding="ascii")
    return library


def _load_library(library_path: Path | None = None, *, build: bool = True):
    path = Path(library_path) if library_path is not None else DEFAULT_LIBRARY
    if build and (library_path is None or not path.exists()):
        path = build_library(path.parent)
    elif not path.exists():
        raise XbrzError(f"xBRZ library does not exist: {path}")
    try:
        library = ctypes.CDLL(str(path))
    except OSError as exc:
        raise XbrzError(f"cannot load xBRZ library {path}: {exc}") from exc
    function = library.srwz_xbrz_scale_rgba
    function.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.c_int, ctypes.c_int, ctypes.c_int]
    function.restype = ctypes.c_int
    return library, function


def scale_rgba(image: np.ndarray, factor: int, library_path: Path | None = None,
               *, build: bool = True) -> np.ndarray:
    """Scale an ``(h, w, 4)`` uint8 RGBA array with genuine xBRZ.

    The C ABI performs the xBRZ ARGB conversion explicitly, avoiding the
    common red/blue swap caused by passing Pillow bytes as a uint32 array.
    """

    if not 2 <= int(factor) <= 6:
        raise ValueError("xBRZ factor must be between 2 and 6")
    array = np.asarray(image)
    if array.dtype != np.uint8 or array.ndim != 3 or array.shape[2] != 4:
        raise ValueError("expected an (h, w, 4) uint8 RGBA array")
    if array.shape[0] == 0 or array.shape[1] == 0:
        raise ValueError("image dimensions must be positive")
    source = np.ascontiguousarray(array, dtype=np.uint8)
    height, width = source.shape[:2]
    result = np.empty((height * factor, width * factor, 4), dtype=np.uint8)
    _library, function = _load_library(library_path, build=build)
    status = function(source.ctypes.data, result.ctypes.data,
                      int(width), int(height), int(factor))
    if status != 0:
        raise XbrzError(f"xBRZ call failed with status {status}")
    return result


def scale_file(input_path: Path, output_path: Path, factor: int,
               library_path: Path | None = None) -> None:
    """Scale a PNG/image file and write an RGBA PNG."""

    from PIL import Image
    with Image.open(input_path) as image:
        rgba = np.asarray(image.convert("RGBA"), dtype=np.uint8)
    result = scale_rgba(rgba, factor, library_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(result, "RGBA").save(output_path, format="PNG")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="build the local xBRZ shared library")
    build.add_argument("--build-dir", type=Path, default=DEFAULT_BUILD_DIR)
    build.add_argument("--force", action="store_true")
    scale = sub.add_parser("scale", help="scale an image with xBRZ")
    scale.add_argument("--input", type=Path, required=True)
    scale.add_argument("--output", type=Path, required=True)
    scale.add_argument("--factor", type=int, choices=range(2, 7), default=4)
    scale.add_argument("--library", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            print(build_library(args.build_dir, force=args.force))
        else:
            scale_file(args.input, args.output, args.factor, args.library)
            print(args.output)
        return 0
    except (XbrzError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
