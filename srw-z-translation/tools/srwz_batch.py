#!/usr/bin/env python3
"""Batch SRW Z ISO/directory texture extraction and local HD packaging.

This is the owner-side entry point for the complete local workflow.  It reads
an ISO9660 image (or an already extracted directory) without modifying either,
finds structural TIM2 pictures in raw files and sequentially decoded BanLZ
records, writes original PNGs, and scales them with the vendored xBRZ when
requested.  Optional Shade Boost previews are written separately and never
replace the raw originals, xBRZ outputs, or PCSX2 replacements: PCSX2 applies
that display effect after scene composition.  PCSX2 replacement names are
emitted only when the required GS hashes can actually be calculated.
Ambiguous palette/TEXA/region cases are listed in ``report.json`` rather than
silently guessed.

No game bytes are uploaded by this program.  The output is entirely local.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Sequence

import numpy as np

try:  # Direct execution from a kit and package-style imports in tests.
    from . import iso9660
    from . import srwz_color as color
    from . import srwz_extras as extras
    from . import srwz_realesrgan as realesrgan
    from . import srwz_texture as texture
    from . import xbrz
except ImportError:  # pragma: no cover - used by the Windows BAT
    import iso9660
    import srwz_color as color
    import srwz_extras as extras
    import srwz_realesrgan as realesrgan
    import srwz_texture as texture
    import xbrz


# These names are known from the SRW Z layout work to contain BanLZ records.
# Unknown files are also probed when their first header is plausible, but a
# failed probe of an unrelated raw file is not reported as a game-data error.
KNOWN_BANLZ_NAMES = {
    "tbg.bin", "trb.bin", "tci.bin", "tici.bin", "twp.bin",
    "mapmodel.bin", "stage.bin", "hsfc.bin", "compdata.bn", "tba.bin",
    "mtvzknkw.bin", "mtvzknpt.bin", "mtvzknrt.bin", "mtv_bgc.bin",
    "mtv_prop.bin", "kvpdata.bin", "tricmn.bin", "veff2dx.bin", "aiddata.bin",
}
DEFAULT_MAX_FILE_BYTES = 1024 * 1024 * 1024
DEFAULT_MAX_BANLZ_OUTPUT = 512 * 1024 * 1024


@dataclass
class View:
    """One raw or decompressed byte stream containing structural pictures."""

    source: str
    kind: str
    record: int
    container_offset: int
    data: bytes
    pictures: list[dict]

    @property
    def label(self) -> str:
        return self.kind if self.record < 0 else f"{self.kind}[{self.record}]"


@dataclass
class InputFile:
    path: str
    data: bytes
    sha256: str


@dataclass(frozen=True)
class PaletteSpec:
    unit: int
    entries: int
    permutation: str

    @property
    def label(self) -> str:
        return f"u{self.unit}_{self.permutation}"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _basename(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1].lower()


def _first_nonzero(data: bytes) -> int:
    position = 0
    while position < len(data) and data[position] == 0:
        position += 1
    return position


def _plausible_banlz_header(data: bytes, max_output: int) -> bool:
    """Cheap header sanity check; never scans for a header in the middle."""

    position = _first_nonzero(data)
    if position >= len(data):
        return False
    try:
        banlz = texture._banlz_module()
        total, _flags, payload = banlz.parse_header(data, position)
        if total is None or not 0 < total <= max_output or payload >= len(data):
            return False
        # A varint header alone is also produced by ordinary ASCII/binary
        # files.  Require the first token and its literal bytes to be present;
        # this rejects ROOT!/SPLIT!!-style false probes without decompressing
        # an attacker-controlled output size here.
        cursor = payload + 1
        token = data[payload]
        literal_count = token & 0x0F
        if literal_count == 0:
            literal_count, cursor = banlz._varint(data, cursor)
        reference_count = token >> 4
        if reference_count == 0:
            _value, cursor = banlz._varint(data, cursor)
        if literal_count == 0 or cursor + literal_count > len(data):
            return False
        return True
    except Exception:
        return False


def discover_views(
    data: bytes,
    source: str,
    *,
    try_banlz: bool = True,
    max_banlz_output: int = DEFAULT_MAX_BANLZ_OUTPUT,
) -> tuple[list[View], list[dict]]:
    """Return raw and sequentially decompressed views plus explicit errors.

    A raw view is always scanned.  BanLZ traversal starts only at byte zero
    (after zero padding), never at an invented interior offset.  This avoids
    the false positives produced by naive magic-byte probing.
    """

    raw_pictures = texture.find_tim2(data, source=source)
    views = [View(source, "raw", -1, 0, data, raw_pictures)]
    errors: list[dict] = []
    # A file whose first record is already TIM2 is a raw texture container,
    # not a BanLZ stream.  Avoid manufacturing a codec error for known raw
    # files such as KvMData.bin and jtim.bin.
    if data.startswith(b"TIM2") and raw_pictures:
        return views, errors
    if not try_banlz or not data:
        return views, errors
    known = _basename(source) in KNOWN_BANLZ_NAMES
    # A raw texture container can have an arbitrary prefix (jtim.bin/op0.bin
    # do exactly that).  Its prefix must not be mistaken for a BanLZ stream
    # merely because a few bytes happen to form a plausible varint.  Known
    # archive names retain the sequential probe so a corrupt archive remains
    # visible in the audit instead of being silently ignored.
    if raw_pictures and not known:
        return views, errors
    if not known and not _plausible_banlz_header(data, max_banlz_output):
        return views, errors
    try:
        records = texture.iter_banlz_records(
            data, max_output_bytes=max_banlz_output, max_records=10000
        )
        for record in records:
            if "error" in record:
                errors.append({
                    "source": source,
                    "view": "banlz",
                    "record": record.get("record"),
                    "container_offset": record.get("container_off"),
                    "error": record["error"],
                })
                break
            stream = record["stream"]
            pictures = texture.find_tim2(
                stream, source=source, record=record["record"],
                container_offset=record["container_off"],
            )
            views.append(View(
                source, "banlz", record["record"], record["container_off"],
                stream, pictures,
            ))
    except Exception as exc:  # codec/import failures are explicit, not silent
        errors.append({"source": source, "view": "banlz", "error": repr(exc)})
    return views, errors


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def iter_input_files(
    *, iso: Path | None = None, input_dir: Path | None = None,
    output_dir: Path | None = None, max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> tuple[Iterator[InputFile], list[dict], dict]:
    """Yield files from an ISO or directory and collect source-level errors.

    The generator keeps the ISO open only while yielding its members.  Each
    member is read and released before the next one, rather than loading the
    complete disc image.
    """

    errors: list[dict] = []
    metadata: dict = {"mode": "iso" if iso is not None else "directory"}
    if iso is not None:
        image = iso9660.Iso9660Image(iso)
        metadata["iso_inventory"] = image.inventory()

        def iso_files() -> Iterator[InputFile]:
            try:
                for member in image.members():
                    try:
                        data = image.read_member(member, max_bytes=max_file_bytes)
                    except Exception as exc:
                        errors.append({"source": member.path, "error": str(exc)})
                        continue
                    yield InputFile(member.path, data, _sha256(data))
            finally:
                image.close()
        return iso_files(), errors, metadata

    assert input_dir is not None
    root = input_dir.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise iso9660.Iso9660Error(f"input directory is not a directory: {root}")
    metadata["input_root"] = str(root)

    def directory_files() -> Iterator[InputFile]:
        for path in sorted(root.rglob("*"), key=lambda p: str(p).casefold()):
            if not path.is_file():
                continue
            if output_dir is not None and _inside(path, output_dir):
                continue
            try:
                size = path.stat().st_size
                if size > max_file_bytes:
                    errors.append({
                        "source": str(path.relative_to(root)),
                        "error": f"file size {size} exceeds limit {max_file_bytes}",
                    })
                    continue
                data = path.read_bytes()
                relative = path.relative_to(root).as_posix()
                yield InputFile(relative, data, _sha256(data))
            except Exception as exc:
                errors.append({"source": str(path), "error": repr(exc)})
    return directory_files(), errors, metadata


def _slug(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return (value or "texture")[:100]


def _conflict_directory(output: Path, name: str) -> Path:
    # Do not make the audit directory itself look like a PNG file.
    stem = name[:-4] if name.lower().endswith(".png") else name
    return output / "conflicts" / _slug(stem)


def candidate_id(source: str, view: View, picture: dict, suffix: str = "") -> str:
    """Stable, collision-resistant local filename stem."""

    identity = (
        f"{source}|{view.label}|{picture['tim2_off']:x}|"
        f"{picture['pic_index']}|{suffix}"
    ).encode("utf-8")
    digest = hashlib.sha1(identity).hexdigest()[:12]
    base = _slug(_basename(source))
    return f"{base}_{picture['tim2_off']:x}_p{picture['pic_index']}_{digest}{suffix and '_' + _slug(suffix)}"


def _is_direct(picture: dict) -> bool:
    return picture["psm"] in (texture.PSMCT16, texture.PSMCT24, texture.PSMCT32)


def _palette_specs_for(image_picture: dict, palette_picture: dict,
                       max_units: int = 64) -> tuple[list[PaletteSpec], list[str]]:
    """Enumerate CLUT units for an explicit image/palette pair.

    The image determines the index width; the palette picture determines the
    CLUT storage type and available units.  This distinction matters for
    multi-picture TIM2 records and for an explicitly supplied external CLUT.
    """

    if _is_direct(image_picture):
        return [], []
    entries = 16 if image_picture["psm"] in (texture.PSMT4, texture.PSMT4HL, texture.PSMT4HH) else 256
    clut_type = palette_picture.get("clut_type")
    if clut_type not in (1, 3) or palette_picture.get("clut_sz", 0) <= 0:
        return [], ["TIM2 record has no structurally usable CLUT for this indexed picture"]
    entry_size = 2 if clut_type == 1 else 4
    unit_bytes = entries * entry_size
    available = palette_picture["clut_sz"] // unit_bytes
    if available <= 0:
        return [], ["CLUT is shorter than one complete palette unit"]
    if available > max_units:
        warnings = [f"CLUT has {available} units; only first {max_units} were enumerated"]
    else:
        warnings = []
    if clut_type == 1:
        permutations = ["none"]
        if entries == 16:
            permutations.append("pcsx2-t16i4")
        elif entries == 32:
            permutations.append("pcsx2-t16i8")
    else:
        if entries == 256:
            permutations = ["tested-256", "none"]
        elif entries == 16:
            permutations = ["pcsx2-t32i4", "none"]
        else:
            permutations = ["none"]
    specs = [
        PaletteSpec(unit, entries, permutation)
        for unit in range(min(available, max_units))
        for permutation in permutations
    ]
    return specs, warnings


def _palette_specs(picture: dict, max_units: int = 64) -> tuple[list[PaletteSpec], list[str]]:
    """Enumerate only structurally present CLUT units, never pixel matches."""

    return _palette_specs_for(picture, picture, max_units)


def _decode_indexed(picture: dict, data: bytes, spec: PaletteSpec,
                    alpha: texture.AlphaMode, palette_picture: dict | None = None,
                    palette_data: bytes | None = None) -> np.ndarray:
    if palette_picture is None:
        palette_picture = picture
    if palette_data is None:
        palette_data = data
    indices = texture.indexed_indices(picture, data)
    palette = texture.palette_rgba(
        palette_picture, palette_data, unit=spec.unit, alpha=alpha, entries=spec.entries,
        permutation=spec.permutation,
    )
    if int(indices.max(initial=0)) >= len(palette):
        raise texture.DecodeError("image index exceeds selected palette")
    return palette[indices]


def _write_png(path: Path, rgba: np.ndarray) -> None:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.ascontiguousarray(rgba, dtype=np.uint8), "RGBA").save(
        path, format="PNG"
    )


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class BatchRunner:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.upscale = getattr(args, "upscale", "xbrz")
        self.d_target_width = getattr(args, "d_target_width", None)
        self._d_model = None
        if self.d_target_width is not None and self.d_target_width <= 0:
            raise ValueError("--d-target-width must be positive")
        if self.upscale not in ("xbrz", "d"):
            raise ValueError("upscale must be xbrz or d")
        if self.upscale == "d":
            if self.d_target_width is None:
                self.d_target_width = 3840
            if getattr(args, "factor", 4) != 4:
                raise ValueError("selected D is Real-ESRGAN Anime 6B x4; --factor must be 4")
            if getattr(args, "target_4k", False) or getattr(args, "target_width", None) is not None:
                raise ValueError("D uses --d-target-width for aspect-preserving 4K output, not a canvas")
        self.output = Path(args.output_dir).expanduser().resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.records: list[dict] = []
        self.errors: list[dict] = []
        self.warnings: list[str] = []
        self.file_reports: list[dict] = []
        self.replacement_owners: dict[str, tuple[str, str]] = {}
        self._texture_hash_cache: dict[tuple, tuple[str | None, str | None]] = {}
        self._palette_hash_cache: dict[tuple, tuple[str | None, str | None]] = {}
        self._scaler_ready = False
        self.preview_alpha = texture.AlphaMode(
            args.alpha_ta0 if args.alpha_ta0 is not None else 128,
            args.alpha_ta1 if args.alpha_ta1 is not None else 128,
            args.alpha_aem if args.alpha_aem is not None else 0,
        )
        self.alpha_explicit = any(
            value is not None for value in (args.alpha_ta0, args.alpha_ta1, args.alpha_aem)
        )
        # This is a separate visual preview only.  The raw RGBA array continues
        # through xBRZ and into replacements, because PCSX2 applies Shade Boost
        # after scene composition rather than while loading a replacement PNG.
        self.color_preview = color.preview_from_args(args)
        self.category_map = extras.load_category_map(getattr(args, "category_map", None))
        self.palette_associations = extras.load_palette_associations(
            getattr(args, "palette_associations", None)
        )
        self._palette_view_cache: dict[tuple[str, str], View] = {}
        self._palette_iso = None
        # One ledger row per structural picture; candidate records remain in
        # ``records`` because several palette variants can belong to one row.
        self.picture_ledger: list[dict] = []
        self._picture_index: dict[tuple, dict] = {}
        self.rejections: list[dict] = []
        self.scale_failures = 0
        target_4k = bool(getattr(args, "target_4k", False))
        target_width = getattr(args, "target_width", None)
        target_height = getattr(args, "target_height", None)
        if target_4k and (target_width is not None or target_height is not None):
            raise ValueError("--target-4k cannot be combined with custom canvas dimensions")
        if not target_4k and (target_width is None) != (target_height is None):
            raise ValueError("--target-width and --target-height must be supplied together")
        if target_4k or target_width is not None:
            if args.factor < 2:
                raise ValueError("an exact target canvas requires --factor 2 or greater")
            self.target_dimensions = (
                int(target_width if target_width is not None else 3840),
                int(target_height if target_height is not None else 2160),
            )
            if min(self.target_dimensions) <= 0:
                raise ValueError("4K/target canvas dimensions must be positive")
        else:
            self.target_dimensions = None

    @staticmethod
    def _key(source: str, view: str, offset: int, picture: int) -> tuple[str, str, int, int]:
        return source, view, offset, picture

    def _category(self, source: str, view: View, picture: dict) -> str:
        return extras.category_for(
            self.category_map, source, view.label, picture["tim2_off"], picture["pic_index"]
        )

    def _load_palette_view(self, source: str, label: str, current_source: str,
                           current_view: View) -> View:
        """Load only an explicitly referenced palette view, on demand."""

        if source == current_source and label == current_view.label:
            return current_view
        key = (source, label)
        if key in self._palette_view_cache:
            return self._palette_view_cache[key]
        if self.args.iso is not None:
            if self._palette_iso is None:
                self._palette_iso = iso9660.Iso9660Image(self.args.iso)
            members = self._palette_iso.members()
            member = next((m for m in members if m.path == source), None)
            if member is None:
                folded = source.casefold()
                matches = [m for m in members if m.path.casefold() == folded]
                if len(matches) == 1:
                    member = matches[0]
            if member is None:
                raise texture.DecodeError(f"palette source {source!r} is not in the ISO")
            data = self._palette_iso.read_member(member, max_bytes=self.args.max_file_bytes)
        else:
            assert self.args.input_dir is not None
            root = Path(self.args.input_dir).expanduser().resolve()
            path = (root / source).resolve()
            if not _inside(path, root) or not path.is_file():
                raise texture.DecodeError(f"palette source {source!r} is outside the input directory")
            if path.stat().st_size > self.args.max_file_bytes:
                raise texture.DecodeError(f"palette source {source!r} exceeds the file-size limit")
            data = path.read_bytes()
        views, errors = discover_views(
            data, source, try_banlz=not self.args.no_banlz,
            max_banlz_output=self.args.max_banlz_output,
        )
        view = next((item for item in views if item.label == label), None)
        if view is None:
            raise texture.DecodeError(
                f"palette view {label!r} was not discovered in {source!r}; errors={errors}"
            )
        # Keep the on-demand cache bounded; a full ISO can contain many large
        # BanLZ views and must not be retained just because it was a palette.
        if len(self._palette_view_cache) >= 4:
            self._palette_view_cache.clear()
        self._palette_view_cache[key] = view
        return view

    @staticmethod
    def _palette_picture(view: View, reference: dict) -> dict:
        matches = [
            picture for picture in view.pictures
            if picture["tim2_off"] == reference["tim2_offset"]
            and picture["pic_index"] == reference["picture"]
        ]
        if len(matches) != 1:
            raise texture.DecodeError(
                f"palette picture {reference} was not found uniquely in {view.source}/{view.label}"
            )
        return matches[0]

    def _explicit_variants(self, source: str, view: View, picture: dict) -> list[dict] | None:
        associations = extras.associations_for(
            self.palette_associations, source, view.label,
            picture["tim2_off"], picture["pic_index"],
        )
        if associations is None:
            return None
        variants: list[dict] = []
        errors: list[str] = []
        for index, association in enumerate(associations):
            reference = association["palette"]
            try:
                palette_view = self._load_palette_view(
                    reference["source"], reference["view"], source, view
                )
                palette_picture = self._palette_picture(palette_view, reference)
                entries = association["entries"]
                if entries is None:
                    entries = 16 if picture["psm"] in (
                        texture.PSMT4, texture.PSMT4HL, texture.PSMT4HH
                    ) else 256
                spec = PaletteSpec(association["unit"], entries, association["permutation"])
                variants.append({
                    "spec": spec, "palette_picture": palette_picture,
                    "palette_data": palette_view.data, "palette_reference": reference,
                    "suffix": f"explicit{index}_{spec.label}",
                })
            except Exception as exc:
                reason = f"association {index}: {exc}"
                errors.append(reason)
                self._record_rejection(
                    source, view, picture,
                    candidate_id(source, view, picture, f"explicit{index}_invalid"),
                    reason, kind="palette_association",
                )
        if errors:
            message = "; ".join(errors)
            self.warnings.append(f"{source} @{picture['tim2_off']:x}: {message}")
            if not variants:
                raise texture.DecodeError(message)
        return variants

    def close(self) -> None:
        if self._palette_iso is not None:
            self._palette_iso.close()
            self._palette_iso = None
        self._palette_view_cache.clear()
        self._picture_index.clear()

    @staticmethod
    def _picture_identity(source: str, view: View, picture: dict) -> tuple:
        return (source, view.label, picture["tim2_off"], picture["pic_index"])

    def _ensure_picture(self, source: str, view: View, picture: dict) -> dict:
        """Return the single coverage row for a structural picture."""

        identity = self._picture_identity(source, view, picture)
        existing = self._picture_index.get(identity)
        if existing is not None:
            return existing
        entry = {
            "source": source, "view": view.label,
            "container_offset": view.container_offset,
            "tim2_offset": picture["tim2_off"], "picture": picture["pic_index"],
            "psm": picture["psm"], "dimensions": [picture["w"], picture["h"]],
            "mip": picture.get("mip"), "category": self._category(source, view, picture),
            "status": "not_processed", "reason": None,
            "candidates": [], "rejections": [],
        }
        self.picture_ledger.append(entry)
        self._picture_index[identity] = entry
        return entry

    def _record_rejection(self, source: str, view: View, picture: dict,
                          candidate: str, reason: str, *, kind: str = "decode") -> None:
        self.rejections.append({
            "source": source, "view": view.label,
            "tim2_offset": picture["tim2_off"], "picture": picture["pic_index"],
            "candidate_id": candidate, "kind": kind, "reason": reason,
        })

    def process_picture(self, source: str, view: View, picture: dict) -> None:
        """Process one picture and finalize its picture-level coverage row."""

        ledger = self._ensure_picture(source, view, picture)
        record_start = len(self.records)
        rejection_start = len(self.rejections)
        try:
            self._process_picture(source, view, picture)
        finally:
            new_records = self.records[record_start:]
            ledger["candidates"] = [
                {"candidate_id": record.get("candidate_id"), "status": record.get("status"),
                 "original": record.get("original")}
                for record in new_records
            ]
            ledger["rejections"] = self.rejections[rejection_start:]
            decoded = [record for record in new_records if record.get("status") == "decoded"]
            unresolved = [record for record in new_records if record.get("status") == "unresolved"]
            if decoded:
                ledger["status"] = "decoded"
                ledger["reason"] = None
            elif unresolved:
                ledger["status"] = "unresolved"
                ledger["reason"] = unresolved[0].get("reason")
            else:
                ledger["status"] = "unresolved"
                ledger["reason"] = "picture processing produced no candidate record"

    def _texture_hash(self, picture: dict, data: bytes) -> tuple[str | None, str | None]:
        direct_alpha = picture["psm"] in (texture.PSMCT16, texture.PSMCT24)
        alpha = self.preview_alpha if direct_alpha and self.alpha_explicit else None
        if direct_alpha and alpha is None:
            return None, "runtime TEXA was not explicitly supplied for direct 16/24-bit hashing"
        key = (id(picture), alpha.ta0 if alpha else None,
               alpha.ta1 if alpha else None, alpha.aem if alpha else None)
        if key not in self._texture_hash_cache:
            if self.args.no_hash:
                self._texture_hash_cache[key] = (None, "hashing disabled by --no-hash")
            else:
                try:
                    self._texture_hash_cache[key] = (texture.gs_hash(picture, data, alpha), None)
                except Exception as exc:
                    self._texture_hash_cache[key] = (None, str(exc))
        return self._texture_hash_cache[key]

    def _palette_hash(self, picture: dict, data: bytes, spec: PaletteSpec,
                      palette_picture: dict | None = None,
                      palette_data: bytes | None = None) -> tuple[str | None, str | None]:
        if palette_picture is None:
            palette_picture = picture
        if palette_data is None:
            palette_data = data
        key = (id(palette_picture), spec.unit, spec.entries, spec.permutation,
               self.preview_alpha.ta0, self.preview_alpha.ta1, self.preview_alpha.aem)
        if key not in self._palette_hash_cache:
            try:
                self._palette_hash_cache[key] = (
                    texture.palette_hash(
                        palette_picture, palette_data, unit=spec.unit, alpha=self.preview_alpha,
                        entries=spec.entries, permutation=spec.permutation,
                    ), None,
                )
            except Exception as exc:
                self._palette_hash_cache[key] = (None, str(exc))
        return self._palette_hash_cache[key]

    def _scale(self, rgba: np.ndarray) -> tuple[np.ndarray | None, str | None, dict]:
        """Scale with the selected algorithm, never with a silent fallback."""

        if self.upscale == "d":
            try:
                if self._d_model is None:
                    self._d_model = realesrgan.RealESRGAN(getattr(self.args, "model", None))
                scaled, metadata = self._d_model.upscale(
                    rgba, target_width=self.d_target_width
                )
                return scaled, None, metadata
            except Exception as exc:
                return None, f"Real-ESRGAN D scaling failed: {exc}", {}

        target = self.target_dimensions
        if target is not None and self.args.factor == 1:
            return None, "an exact target canvas requires xBRZ factor 2 or greater", {}
        if self.args.factor == 1 and target is None:
            return rgba, None, {"algorithm": "none", "factor": 1,
                                "dimensions": [rgba.shape[1], rgba.shape[0]],
                                "canvas": "none"}
        try:
            if not self._scaler_ready:
                self._scaler_ready = True
            scaled = xbrz.scale_rgba(rgba, self.args.factor, self.args.library)
            metadata = {
                "algorithm": "xBRZ", "factor": self.args.factor,
                "source_dimensions": [rgba.shape[1], rgba.shape[0]],
                "scaled_dimensions": [scaled.shape[1], scaled.shape[0]],
            }
            if target is None:
                return scaled, None, {**metadata, "canvas": "none"}
            target_w, target_h = target
            if scaled.shape[1] > target_w or scaled.shape[0] > target_h:
                raise ValueError(
                    f"xBRZ output {scaled.shape[1]}x{scaled.shape[0]} exceeds target "
                    f"{target_w}x{target_h}; choose a smaller factor or a larger canvas"
                )
            canvas = np.zeros((target_h, target_w, 4), dtype=np.uint8)
            canvas[:scaled.shape[0], :scaled.shape[1]] = scaled
            return canvas, None, {
                **metadata, "dimensions": [target_w, target_h],
                "canvas": "transparent right/bottom padding; no additional resampling",
                "target_dimensions": [target_w, target_h],
            }
        except Exception as exc:
            return None, f"xBRZ scaling failed: {exc}", {}

    def _register_replacement(self, name: str, path: Path, candidate: str) -> tuple[bool, str | None]:
        digest = _file_sha256(path)
        previous = self.replacement_owners.get(name)
        if previous is not None:
            if previous[1] == digest:
                return True, None
            conflict = _conflict_directory(self.output, name)
            conflict.mkdir(parents=True, exist_ok=True)
            # Preserve both colliding outputs without overwriting either.
            target = conflict / f"{_slug(candidate)}.png"
            target.write_bytes(path.read_bytes())
            return False, f"replacement name collision with {previous[0]}; kept in conflicts/"
        target = self.output / "replacements" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
        self.replacement_owners[name] = (candidate, digest)
        return True, None

    def _finalize_replacements(self) -> None:
        """Make duplicate/conflicting PCSX2 names explicit and safe.

        Several structural palette candidates can legitimately produce the
        same GS hash and the same pixels.  They still need to be visible as
        duplicate candidates.  If the same PCSX2 name has different output
        bytes, no member of that group is presented as a ready replacement:
        every available image is preserved under ``conflicts/`` and the
        canonical file is removed from ``replacements/``.
        """

        groups: dict[str, list[dict]] = {}
        for record in self.records:
            name = record.get("replacement_name")
            if record.get("status") == "decoded" and name:
                groups.setdefault(name, []).append(record)
        for name, group in groups.items():
            if len(group) < 2:
                continue
            for record in group:
                record["replacement_collision"] = True
            output_hashes = []
            for record in group:
                hd = record.get("hd")
                path = self.output / hd if hd else None
                output_hashes.append(_file_sha256(path) if path and path.is_file() else None)
            known_hashes = {digest for digest in output_hashes if digest is not None}
            conflict = (
                any(record.get("replacement_conflict") for record in group)
                or len(known_hashes) != 1
                or any(digest is None for digest in output_hashes)
                or not (self.output / "replacements" / name).is_file()
            )
            if conflict:
                conflict_dir = _conflict_directory(self.output, name)
                conflict_dir.mkdir(parents=True, exist_ok=True)
                for record, digest in zip(group, output_hashes):
                    if digest is None:
                        continue
                    source = self.output / record["hd"]
                    target = conflict_dir / f"{_slug(record['candidate_id'])}.png"
                    if target.exists() and _file_sha256(target) != digest:
                        target = conflict_dir / f"{_slug(record['candidate_id'])}-{digest[:12]}.png"
                    target.write_bytes(source.read_bytes())
                # The old canonical file is not safe when another candidate
                # with this PCSX2 name has different bytes.
                (self.output / "replacements" / name).unlink(missing_ok=True)
                for record in group:
                    record["replacement_file"] = None
                    record["replacement_pending"] = True
                    record["replacement_conflict"] = True
                    if not record.get("replacement_error"):
                        record["replacement_error"] = (
                            "replacement name collision; candidate preserved in conflicts/"
                        )
                self.warnings.append(
                    f"replacement name {name}: {len(group)} candidates have conflicting or "
                    "incomplete outputs; all are pending and preserved in conflicts/"
                )
            else:
                self.warnings.append(
                    f"replacement name {name}: {len(group)} identical candidate outputs; "
                    "one canonical file retained"
                )

    def _unresolved(self, source: str, view: View, picture: dict, reason: str,
                    suffix: str = "") -> dict:
        record = {
            "source": source, "view": view.label,
            "container_offset": view.container_offset,
            "tim2_offset": picture["tim2_off"], "picture": picture["pic_index"],
            "psm": picture["psm"], "dimensions": [picture["w"], picture["h"]],
            "mip": picture.get("mip"), "status": "unresolved", "reason": reason,
            "category": self._category(source, view, picture),
            "candidate_id": candidate_id(source, view, picture, suffix),
            "replacement_name": None, "replacement_file": None,
            "replacement_pending": True, "replacement_collision": False,
            "replacement_conflict": False,
        }
        self.records.append(record)
        return record

    def _process_picture(self, source: str, view: View, picture: dict) -> None:
        """Decode one picture using only explicit or structurally present CLUTs.

        An association manifest, when present for this picture, takes precedence
        over automatic same-record candidates.  This prevents a missing external
        CLUT from being silently replaced by a plausible but unverified palette.
        """

        direct = _is_direct(picture)
        variants: list[dict] = []
        if not direct:
            try:
                explicit = self._explicit_variants(source, view, picture)
            except Exception as exc:
                self._unresolved(source, view, picture, f"explicit palette association failed: {exc}")
                return
            if explicit is not None:
                variants = explicit
            else:
                specs, palette_warnings = _palette_specs(picture)
                if palette_warnings:
                    self.warnings.extend(f"{source}: {warning}" for warning in palette_warnings)
                variants = [
                    {"spec": spec, "palette_picture": picture, "palette_data": view.data,
                     "palette_reference": None, "suffix": spec.label}
                    for spec in specs
                ]
                if not variants:
                    self._unresolved(
                        source, view, picture,
                        palette_warnings[0] if palette_warnings else "palette required",
                    )
                    return
        else:
            variants = [{"spec": None, "palette_picture": None, "palette_data": None,
                         "palette_reference": None, "suffix": ""}]
        if not variants:
            self._unresolved(source, view, picture, "no explicit palette associations supplied")
            return

        tex0_hash, tex0_error = self._texture_hash(picture, view.data)
        if tex0_error:
            self.warnings.append(f"{source} @{picture['tim2_off']:x}: TEX0 hash: {tex0_error}")
        decoded_any = False
        variant_errors: list[str] = []
        for variant in variants:
            spec = variant["spec"]
            suffix = variant["suffix"]
            cid = candidate_id(source, view, picture, suffix)
            palette_picture = variant["palette_picture"]
            palette_data = variant["palette_data"]
            try:
                if direct:
                    rgba = texture.decode_direct(picture, view.data, self.preview_alpha)
                    clut_hash = None
                    clut_error = None
                else:
                    assert spec is not None
                    rgba = _decode_indexed(
                        picture, view.data, spec, self.preview_alpha,
                        palette_picture, palette_data,
                    )
                    clut_hash, clut_error = self._palette_hash(
                        palette_picture, palette_data, spec, palette_picture, palette_data
                    )
            except Exception as exc:
                reason = f"{suffix or 'direct'}: {exc}"
                variant_errors.append(reason)
                self._record_rejection(source, view, picture, cid, reason)
                continue

            decoded_any = True

            original = self.output / "originals" / f"{cid}.png"
            _write_png(original, rgba)
            scaled, scale_error, scale_metadata = self._scale(rgba)
            hd_path: Path | None = None
            preview_path: Path | None = None
            if scale_error:
                self.scale_failures += 1
                self.warnings.append(f"{source} @{picture['tim2_off']:x} {suffix}: {scale_error}")
                self._record_rejection(source, view, picture, cid, scale_error, kind="scale")
            else:
                if self.args.factor == 1 and self.target_dimensions is None:
                    hd_path = original
                else:
                    hd_path = self.output / "hd" / f"{cid}.png"
                    _write_png(hd_path, scaled)  # type: ignore[arg-type]
                if self.color_preview is not None:
                    # Display-stage previews never alter raw originals or xBRZ output.
                    preview = self.color_preview.apply(scaled)  # type: ignore[arg-type]
                    preview_path = self.output / "previews" / f"{cid}.png"
                    _write_png(preview_path, preview)

            name: str | None = None
            replacement_error: str | None = scale_error
            if self.target_dimensions is not None:
                replacement_error = (
                    "exact target canvas is an extraction/review output, not a runtime-validated replacement"
                )
            elif tex0_hash is not None and (direct or clut_hash is not None):
                try:
                    name = texture.replacement_name(
                        tex0_hash, clut_hash, picture,
                        alpha=self.preview_alpha if direct and picture["psm"] in (texture.PSMCT16, texture.PSMCT24) and self.alpha_explicit else None,
                    )
                except Exception as exc:
                    replacement_error = str(exc)
            elif direct and picture["psm"] in (texture.PSMCT16, texture.PSMCT24) and not self.alpha_explicit:
                replacement_error = "TEXA required for a direct-color replacement name"
            elif not direct and clut_hash is None:
                replacement_error = clut_error or "CLUT hash unavailable"
            else:
                replacement_error = tex0_error or "TEX0 hash unavailable"

            replacement_written = False
            collision_error = None
            if name and hd_path is not None and self.target_dimensions is None:
                replacement_written, collision_error = self._register_replacement(name, hd_path, cid)
                if collision_error:
                    replacement_error = collision_error
            replacement_file = f"replacements/{name}" if replacement_written else None
            palette_metadata = None
            if not direct:
                assert spec is not None
                palette_metadata = {
                    "unit": spec.unit, "entries": spec.entries,
                    "permutation": spec.permutation,
                    "structural_candidate": variant["palette_reference"] is None,
                    "explicit_association": variant["palette_reference"] is not None,
                }
                if variant["palette_reference"] is not None:
                    palette_metadata["reference"] = variant["palette_reference"]
            record = {
                "source": source, "view": view.label,
                "container_offset": view.container_offset,
                "tim2_offset": picture["tim2_off"], "picture": picture["pic_index"],
                "psm": picture["psm"], "dimensions": [picture["w"], picture["h"]],
                "mip": picture.get("mip"), "candidate_id": cid,
                "category": self._category(source, view, picture),
                "status": "decoded", "runtime_validated": False,
                "palette": palette_metadata,
                "alpha_assumption": [self.preview_alpha.ta0, self.preview_alpha.ta1, self.preview_alpha.aem],
                "alpha_explicit": self.alpha_explicit,
                "original": str(original.relative_to(self.output)),
                "hd": str(hd_path.relative_to(self.output)) if hd_path is not None else None,
                "color_preview": None if preview_path is None else {
                    "file": str(preview_path.relative_to(self.output)),
                    **self.color_preview.as_dict(),  # type: ignore[union-attr]
                },
                "tex0_hash": tex0_hash, "clut_hash": clut_hash,
                "replacement_name": name,
                "replacement_file": replacement_file,
                "replacement_pending": not replacement_written,
                "replacement_collision": False,
                "replacement_conflict": bool(collision_error),
                "replacement_error": replacement_error,
                "scale": scale_metadata or {
                    "algorithm": "none" if self.args.factor == 1 else "xBRZ",
                    "factor": self.args.factor, "error": scale_error,
                },
            }
            self.records.append(record)
        if not decoded_any:
            reason = "; ".join(variant_errors) or "decoding failed"
            self._unresolved(source, view, picture, reason)

def _run(args: argparse.Namespace) -> dict:
    """Execute the batch with a generator that also returns source metadata."""

    runner = BatchRunner(args)
    try:
        return _run_with_runner(args, runner)
    finally:
        runner.close()


def _run_with_runner(args: argparse.Namespace, runner: BatchRunner) -> dict:
    """Execute a batch with an already initialized runner (for tests/callers)."""

    input_iterator, source_errors, source_metadata = iter_input_files(
        iso=args.iso, input_dir=args.input_dir, output_dir=runner.output,
        max_file_bytes=args.max_file_bytes,
    )
    processed = 0
    discovered = 0
    truncated = False
    for input_file in input_iterator:
        # Errors appended during iteration are copied at the end as well.
        views, discovery_errors = discover_views(
            input_file.data, input_file.path, try_banlz=not args.no_banlz,
            max_banlz_output=args.max_banlz_output,
        )
        runner.errors.extend(discovery_errors)
        file_report = {
            "source": input_file.path, "sha256": input_file.sha256,
            "bytes": len(input_file.data), "raw_pictures": len(views[0].pictures),
            "banlz_views": max(0, len(views) - 1),
            "banlz_pictures": sum(len(view.pictures) for view in views[1:]),
        }
        runner.file_reports.append(file_report)
        for view in views:
            for picture in view.pictures:
                discovered += 1
                ledger = runner._ensure_picture(input_file.path, view, picture)
                if args.dry_run:
                    ledger["status"] = "not_processed"
                    continue
                if args.limit and processed >= args.limit:
                    ledger["status"] = "skipped_limit"
                    ledger["reason"] = "picture limit reached; not decoded"
                    truncated = True
                    break
                runner.process_picture(input_file.path, view, picture)
                processed += 1
            if truncated:
                break
        if truncated:
            break
        print(
            f"[{input_file.path}] raw={file_report['raw_pictures']} "
            f"banlz_views={file_report['banlz_views']} "
            f"banlz_pictures={file_report['banlz_pictures']}", flush=True,
        )
    runner.errors.extend(source_errors)
    runner._finalize_replacements()
    categories: dict[str, dict[str, int]] = {}
    for entry in runner.picture_ledger:
        category = entry.get("category", "unclassified")
        status = entry.get("status", "not_processed")
        counts = categories.setdefault(category, {})
        counts[status] = counts.get(status, 0) + 1
    replacement_pending = sum(
        r["status"] == "decoded" and bool(r.get("replacement_pending"))
        for r in runner.records
    )
    collision_names = {
        r["replacement_name"] for r in runner.records
        if r.get("replacement_collision") and r.get("replacement_name")
    }
    conflict_names = {
        r["replacement_name"] for r in runner.records
        if r.get("replacement_conflict") and r.get("replacement_name")
    }
    summary = {
        "files_read": len(runner.file_reports),
        "pictures_discovered": discovered,
        "pictures_processed": processed,
        "dry_run": bool(args.dry_run),
        "decoded_candidates": sum(r["status"] == "decoded" for r in runner.records),
        "decoded_pictures": sum(entry["status"] == "decoded" for entry in runner.picture_ledger),
        "unresolved_pictures": sum(entry["status"] == "unresolved" for entry in runner.picture_ledger),
        "not_processed_pictures": sum(entry["status"] == "not_processed" for entry in runner.picture_ledger),
        "rejected_variants": len(runner.rejections),
        "scale_failures": runner.scale_failures,
        "color_previews": sum(r.get("color_preview") is not None for r in runner.records),
        "unresolved_records": sum(r["status"] == "unresolved" for r in runner.records),
        # A decoded preview can still lack a safe PCSX2 output file (TEXA,
        # region, palette or collision).  Keep that state visible instead of reporting
        # zero unresolved records merely because a PNG was written.
        "replacement_pending": replacement_pending,
        "replacement_candidate_names": len({
            r["replacement_name"] for r in runner.records if r.get("replacement_name")
        }),
        "replacement_collision_names": len(collision_names),
        "replacement_conflict_names": len(conflict_names),
        "replacement_files": len(list((runner.output / "replacements").glob("*.png"))) if (runner.output / "replacements").exists() else 0,
        "truncated": truncated,
        "categories": categories,
        "runtime_validated": False,
        "all_bitmaps_verified": False,
        "coverage_complete": False,
        "upscale": runner.upscale,
        "model_sha256": realesrgan.MODEL_SHA256 if runner.upscale == "d" else None,
        "coverage": extras.coverage_report(
            runner.file_reports, runner.picture_ledger, runner.errors,
            discovered=discovered, processed=processed, truncated=truncated,
            scale_failures=runner.scale_failures, dry_run=bool(args.dry_run),
        ),
    }
    # Generate the optional review sheet before serializing the report so the
    # summary, manifest and contact_sheet.json describe the same artifact.
    if not args.dry_run and not getattr(args, "no_contact_sheet", False):
        try:
            sheet = extras.make_contact_sheet(
                runner.records, runner.output, runner.output / "contact_sheet.png",
                limit=args.contact_sheet_limit, category=args.contact_sheet_category,
            )
            (runner.output / "contact_sheet.json").write_text(
                json.dumps(sheet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            summary["contact_sheet"] = sheet["file"]
        except ValueError as exc:
            summary["contact_sheet"] = None
            summary["contact_sheet_note"] = str(exc)
            if runner.records:
                runner.warnings.append(f"contact sheet: {exc}")
    report = {
        "schema": 1,
        "status": (
            "local selected-D texture output; runtime validation required"
            if runner.upscale == "d" else "local_candidate_package; runtime validation required"
        ),
        "input": source_metadata,
        "summary": summary,
        "files": runner.file_reports,
        "records": runner.records,
        "errors": runner.errors,
        "warnings": runner.warnings,
        "notes": [
            "No ISO or extracted game file was modified or uploaded.",
            "Palette permutations are structural candidates, not inferred runtime associations.",
            "A replacement filename is not proof that PCSX2 will match a texture at runtime.",
            "replacement_name is a candidate; replacement_file is present only for a safe canonical output.",
            "Duplicate names and conflicting outputs are listed in warnings and replacement_collision/replacement_conflict.",
            ("Real-ESRGAN D x4 is used; alpha is Lanczos and no xBRZ/NEAREST fallback exists."
             if runner.upscale == "d" else "xBRZ is used whenever factor > 1; there is no NEAREST fallback."),
            "Unvalidated structural palette candidates remain visible in the audit.",
            "Shade Boost previews are separate post-scale visual comparisons; originals, hd and replacements remain raw.",
            "PCSX2 applies Shade Boost after scene composition, so baking it into replacements can double the display effect.",
        ],
    }
    (runner.output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (runner.output / "manifest.json").write_text(
        json.dumps({"summary": summary, "records": runner.records}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (runner.output / "coverage.json").write_text(
        json.dumps(summary["coverage"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    hd_description = (
        "Real-ESRGAN Anime 6B x4 output; default target width 3840 px, Lanczos alpha\n"
        if runner.upscale == "d" else
        "genuine xBRZ-scaled candidates (when factor > 1; raw RGBA)\n"
    )
    readme = (
        "SRW Z local HD texture output\n"
        "=============================\n\n"
        "originals/  decoded source-resolution candidates (raw RGBA)\n"
        f"hd/         {hd_description}"
        "previews/   optional PCSX2 Shade Boost visual previews only; never copy these to replacements\n"
        "replacements/  safe canonical outputs with computable PCSX2-style names (raw RGBA)\n"
        "conflicts/  colliding names preserved instead of overwritten\n"
        "report.json  source/error/collision audit; replacement_name is a candidate and replacement_file is the safe output\n\n"
        "Copy replacements/ into PCSX2 textures/SLPS-25887/replacements/ "
        "and enable texture replacements only after reviewing report.json. "
        "No runtime association is claimed by this package.\n"
        "PCSX2 Shade Boost is a post-scene display effect. Previews are not replacements;\n"
        "baking that effect into replacements can apply the boost twice in PCSX2.\n"
    )
    (runner.output / "README.txt").write_text(readme, encoding="utf-8")
    return report


def _apply_environment(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    """Apply the Windows kit's optional environment settings after CLI parsing.

    Environment values are fallbacks only; explicit command-line options win.
    Keeping paths out of nested BAT quote expansion also preserves spaces in
    owner-selected directories.
    """

    for variable, attribute in (
        ("SRWZ_HD_CATEGORY_MAP", "category_map"),
        ("SRWZ_HD_PALETTE_ASSOCIATIONS", "palette_associations"),
    ):
        value = os.environ.get(variable)
        if getattr(args, attribute) is None and value:
            setattr(args, attribute, Path(value))
    if args.contact_sheet_category is None and os.environ.get("SRWZ_HD_CONTACT_SHEET_CATEGORY"):
        args.contact_sheet_category = os.environ["SRWZ_HD_CONTACT_SHEET_CATEGORY"]
    target_4k = os.environ.get("SRWZ_HD_TARGET_4K", "").strip().lower()
    if target_4k in ("1", "true", "yes"):
        args.target_4k = True
    elif target_4k not in ("", "0", "false", "no"):
        parser.error("SRWZ_HD_TARGET_4K must be 0/1, false/true or no/yes")
    for variable, attribute in (
        ("SRWZ_HD_TARGET_WIDTH", "target_width"),
        ("SRWZ_HD_TARGET_HEIGHT", "target_height"),
    ):
        value = os.environ.get(variable)
        if value and getattr(args, attribute) is None:
            try:
                setattr(args, attribute, int(value))
            except ValueError:
                parser.error(f"{variable} must be an integer")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--iso", type=Path, help="local PS2 ISO9660 image (read-only)")
    source.add_argument("--input-dir", type=Path, help="directory of already extracted game files")
    parser.add_argument("--output-dir", type=Path, default=Path("srwz-hd-output"))
    parser.add_argument("--factor", type=int, choices=range(1, 7), default=4,
                        help="xBRZ factor; selected D requires factor 4")
    parser.add_argument("--upscale", choices=("xbrz", "d"), default="xbrz",
                        help="xBRZ historical scaler or selected Real-ESRGAN D (default: xbrz)")
    parser.add_argument("--model", type=Path,
                        help="selected D ONNX model; defaults to the bundled model/ directory")
    parser.add_argument("--d-target-width", type=int,
                        help="resize D output to this width with Lanczos, preserving aspect ratio")
    parser.add_argument("--library", type=Path, help="optional xBRZ shared library")
    parser.add_argument(
        "--shade-boost-preview", action="store_true",
        help="write separate PCSX2 Shade Boost previews; never alter replacements",
    )
    parser.add_argument("--shade-boost-brightness", type=int, choices=range(1, 101), default=50)
    parser.add_argument("--shade-boost-contrast", type=int, choices=range(1, 101), default=50)
    parser.add_argument("--shade-boost-saturation", type=int, choices=range(1, 101), default=50)
    parser.add_argument("--shade-boost-gamma", type=int, choices=range(1, 101), default=50)
    parser.add_argument("--alpha-ta0", type=int)
    parser.add_argument("--alpha-ta1", type=int)
    parser.add_argument("--alpha-aem", type=int, choices=(0, 1))
    parser.add_argument("--max-file-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    parser.add_argument("--max-banlz-output", type=int, default=DEFAULT_MAX_BANLZ_OUTPUT)
    parser.add_argument("--no-banlz", action="store_true", help="scan raw bytes only")
    parser.add_argument("--dry-run", action="store_true", help="inventory only; write no images")
    parser.add_argument("--no-hash", action="store_true", help="do not calculate PCSX2 hashes")
    parser.add_argument("--limit", type=int, default=0, help="stop after N pictures (testing only)")
    parser.add_argument("--category-map", type=Path,
                        help="owner-curated JSON mapping offsets to mech/portrait/etc.")
    parser.add_argument("--palette-associations", type=Path,
                        help="explicit JSON image→CLUT references; required for external/missing CLUTs")
    parser.add_argument("--target-4k", action="store_true",
                        help="xBRZ then exact 3840x2160 transparent canvas; never a runtime replacement")
    parser.add_argument("--target-width", type=int,
                        help="custom exact canvas width (requires --target-height)")
    parser.add_argument("--target-height", type=int,
                        help="custom exact canvas height (requires --target-width)")
    parser.add_argument("--contact-sheet-limit", type=int, default=24)
    parser.add_argument("--no-contact-sheet", action="store_true",
                        help="do not generate a review/contact sheet (final installer default)")
    parser.add_argument("--contact-sheet-category", help="only this owner-curated category")
    parser.add_argument("--strict", action="store_true", help="return nonzero if records remain unresolved")
    args = parser.parse_args(argv)
    _apply_environment(args, parser)
    if args.contact_sheet_limit < 1:
        parser.error("--contact-sheet-limit must be positive")
    try:
        report = _run(args)
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        if args.strict and (
            report["summary"]["unresolved_records"]
            or report["summary"]["replacement_pending"]
            or report["summary"]["rejected_variants"]
            or report["summary"]["scale_failures"]
            or report["errors"]
        ):
            return 3
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
