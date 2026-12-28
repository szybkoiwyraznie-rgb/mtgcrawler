"""SRW Z TIM2/GS preview and hashing helpers.

This module deliberately separates three things which are often conflated:

* structural TIM2 parsing and BanLZ record traversal;
* decoding a linear indexed image with an explicitly selected palette;
* reconstructing GS blocks and calculating XXH3 texture/palette hashes.

The indexed decoder and the GS layout were checked against a small set of
owner-supplied PCSX2 control dumps.  That is not proof of runtime TEX0/TEXA or
CLUT association, and it is not a general PS2 texture emulator.  PSMT4HL,
PSMT4HH, PSM36 and direct-color pictures are rejected unless a future
validated implementation is added.

Game inputs and generated images belong in the ignored ``local/`` directory.
The tests use synthetic data and do not require game files.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Sequence

import numpy as np
import xxhash

try:  # Support both ``python tools/srwz_texture.py`` and package imports.
    from .gs_tables import (
        BLOCK_TABLE_4, BLOCK_TABLE_8, COLUMN_TABLE_4, COLUMN_TABLE_8,
        CLUT_T16_I4, CLUT_T16_I8, CLUT_T32_I4, CLUT_T32_I8,
    )
except ImportError:  # pragma: no cover - exercised by the command-line script
    from gs_tables import (
        BLOCK_TABLE_4, BLOCK_TABLE_8, COLUMN_TABLE_4, COLUMN_TABLE_8,
        CLUT_T16_I4, CLUT_T16_I8, CLUT_T32_I4, CLUT_T32_I8,
    )

GS_MEMORY_SIZE = 4 * 1024 * 1024
GS_BLOCK_SIZE = 256
GS_MAX_BLOCKS = GS_MEMORY_SIZE // GS_BLOCK_SIZE
PSMT8 = 19
PSMT4 = 20


class TIM2Error(ValueError):
    """A TIM2 header or picture extent is malformed."""


class DecodeError(ValueError):
    """A picture cannot be decoded without additional information."""


class UnsupportedError(DecodeError):
    """The requested format/layout is deliberately not guessed."""


@dataclass(frozen=True)
class AlphaMode:
    """TEXA values used to expand 16-bit colors.

    TIM2 does not contain the runtime TEXA register.  These values are an
    explicit preview assumption, never evidence about the game's runtime.
    """

    ta0: int = 128
    ta1: int = 128
    aem: int = 0

    def __post_init__(self) -> None:
        for name in ("ta0", "ta1"):
            value = getattr(self, name)
            if not 0 <= value <= 255:
                raise ValueError(f"{name} must be in 0..255")
        if self.aem not in (0, 1):
            raise ValueError("aem must be 0 or 1")


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def _u64(data: bytes, offset: int) -> int:
    return struct.unpack_from("<Q", data, offset)[0]


def parse_tim2(data: bytes, offset: int = 0) -> list[dict]:
    """Parse one TIM2 header and all pictures in its record.

    The inspected SRW Z pictures have a 48-byte picture header, followed by
    the linear image payload and then the CLUT.  Structural checks are not a
    claim that every occurrence of the bytes ``TIM2`` is a game picture.
    """

    if offset < 0 or offset + 16 > len(data) or data[offset:offset + 4] != b"TIM2":
        raise TIM2Error("missing TIM2 header")
    version, _fmt, count = struct.unpack_from("<BBH", data, offset + 4)
    if version != 4 or not 1 <= count <= 64:
        raise TIM2Error(f"unsupported TIM2 header version/count: {version}/{count}")
    pictures: list[dict] = []
    q = offset + 16
    for index in range(count):
        if q + 48 > len(data):
            raise TIM2Error("short picture header")
        total, clut_size, image_size = struct.unpack_from("<III", data, q)
        header_size, clut_count = struct.unpack_from("<HH", data, q + 12)
        pfmt, mip, clut_type, image_type = struct.unpack_from("<BBBB", data, q + 16)
        width, height = struct.unpack_from("<HH", data, q + 20)
        if header_size < 48 or total <= 0 or total < header_size + image_size + clut_size:
            raise TIM2Error(f"invalid picture sizes at {q:#x}")
        if not (0 < width <= 2048 and 0 < height <= 2048):
            raise TIM2Error(f"invalid dimensions at {q:#x}: {width}x{height}")
        image_offset = q + header_size
        clut_offset = image_offset + image_size
        if image_offset + image_size > len(data) or clut_offset + clut_size > len(data):
            raise TIM2Error("picture extent outside input")
        tex0 = _u64(data, q + 24)
        pictures.append({
            "tim2_off": offset,
            "pic_index": index,
            "total": total,
            "clut_sz": clut_size,
            "img_sz": image_size,
            "hdr": header_size,
            "clut_cnt": clut_count,
            "pfmt": pfmt,
            "mip": mip,
            "clut_type": clut_type,
            "img_type": image_type,
            "w": width,
            "h": height,
            "img_off": image_offset,
            "clut_off": clut_offset,
            "tex0": tex0,
            "tbp0": tex0 & 0x3FFF,
            "tbw": (tex0 >> 14) & 0x3F,
            "psm": (tex0 >> 20) & 0x3F,
            "tw": (tex0 >> 26) & 0xF,
            "th": (tex0 >> 30) & 0xF,
            "tex1": _u64(data, q + 32),
            "flags": _u32(data, q + 40),
            "texclut": _u32(data, q + 44),
        })
        q += total
    return pictures


def find_tim2(data: bytes, source: str = "", record: int = -1,
              container_offset: int = 0) -> list[dict]:
    """Find structurally valid TIM2 pictures in a byte stream."""

    found: list[dict] = []
    seen: set[tuple[int, int]] = set()
    position = 0
    while True:
        start = data.find(b"TIM2", position)
        if start < 0:
            break
        position = start + 4
        try:
            pictures = parse_tim2(data, start)
        except (TIM2Error, struct.error):
            continue
        for picture in pictures:
            key = (start, picture["pic_index"])
            if key in seen:
                continue
            seen.add(key)
            found.append({"source": source, "record": record,
                          "container_off": container_offset, **picture})
    return found


def _banlz_module():
    """Load the vendored codec despite the hyphen in its directory name."""

    path = Path(__file__).resolve().parents[1] / "vendor" / "retro-trans" / "tools" / "banlz.py"
    if not path.is_file():
        raise RuntimeError(f"vendored BanLZ codec not found: {path}")
    spec = importlib.util.spec_from_file_location("srwz_vendored_banlz", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load BanLZ codec: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def iter_banlz_records(data: bytes, expected_sizes: Sequence[int] | None = None) -> Iterator[dict]:
    """Yield sequential BanLZ records, or one error and stop.

    This is deliberately sequential.  Scanning for plausible headers inside a
    corrupt stream can manufacture pictures which are not in the game.
    """

    banlz = _banlz_module()
    position = 0
    record = 0
    while position < len(data):
        while position < len(data) and data[position] == 0:
            position += 1
        if position >= len(data):
            return
        start = position
        try:
            total, _flags, payload = banlz.parse_header(data, position)
            if total is None:
                return
            stream, next_position = banlz.decompress_stream(data, payload, total)
        except Exception as exc:
            yield {"error": repr(exc), "record": record, "container_off": start}
            return
        expected = expected_sizes[record] if expected_sizes is not None and record < len(expected_sizes) else None
        if expected_sizes is not None and (record >= len(expected_sizes) or len(stream) != expected):
            yield {"error": f"size mismatch {len(stream)} != {expected}",
                   "record": record, "container_off": start}
            return
        yield {"record": record, "container_off": start, "stream": stream,
               "end": next_position, "declared": total}
        position = next_position
        record += 1


class GsLayout:
    """PCSX2 GS pixel and block addressing for PSMT4 and PSMT8.

    Addresses returned by :meth:`pa` are in storage units: nibbles for 4-bit
    pictures and bytes for 8-bit pictures.  Block numbers are byte-block
    numbers, as used by PCSX2's texture cache.
    """

    def __init__(self, bits: int):
        if bits not in (4, 8):
            raise UnsupportedError(f"GS hash layout is implemented only for 4/8-bit indexed pictures, got {bits}")
        self.bits = bits
        if bits == 8:
            self.page_w, self.page_h = 128, 64
            self.block_w, self.block_h = 16, 16
            self.bt = np.asarray(BLOCK_TABLE_8, dtype=np.int64)
            self.ct = np.asarray(COLUMN_TABLE_8, dtype=np.int64)
            self.page_shift_x, self.page_shift_y = 7, 6
            self.block_shift_x, self.block_shift_y = 4, 4
        else:
            self.page_w, self.page_h = 128, 128
            self.block_w, self.block_h = 32, 16
            self.bt = np.asarray(BLOCK_TABLE_4, dtype=np.int64)
            self.ct = np.asarray(COLUMN_TABLE_4, dtype=np.int64)
            self.page_shift_x, self.page_shift_y = 7, 7
            self.block_shift_x, self.block_shift_y = 5, 4
        self.block_size = self.block_w * self.block_h
        self.page_size = self.block_size * self.bt.size
        self.page_mask = self.page_h - 1
        self.row_y = np.asarray([0, 0, 2, 2, 2, 2, 0, 0], dtype=np.int64)

    def px_offset(self, x, y):
        """Return the page-local storage offset for pixel coordinates."""

        x = np.asarray(x, dtype=np.int64)
        y = np.asarray(y, dtype=np.int64)
        page_x = x // self.page_w
        sub_x = x % self.page_w
        block_id = self.bt[(y // self.block_h) % self.bt.shape[0],
                           (sub_x // self.block_w) % self.bt.shape[1]]
        sub = self.ct[y % self.block_h, sub_x % self.block_w]
        return page_x * self.page_size + block_id * self.block_size + sub

    def pa(self, x, y, bp: int = 0, bw: int = 1):
        """Return a GS storage-unit address using PCSX2's ``pa`` path."""

        if bp < 0 or bw < 0:
            raise ValueError("TBP0/TBW must be nonnegative")
        x = np.asarray(x, dtype=np.int64)
        y = np.asarray(y, dtype=np.int64)
        bw_pages = bw >> (self.page_shift_x - 6)
        base = bp << (self.page_shift_x + self.page_shift_y - 5)
        base = base + (((y & ~self.page_mask) * bw_pages) << self.page_shift_x)
        base = base & ((512 << (self.page_shift_x + self.page_shift_y)) - 1)
        base = base + self.px_offset(np.zeros_like(x), y & self.page_mask)
        row_y = self.row_y[y & 7]
        row = self.px_offset(x % 2048, row_y) - self.px_offset(np.zeros_like(x), row_y)
        return base + row

    def block_numbers(self, width: int, height: int, bp: int = 0, bw: int = 1) -> list[int]:
        """Return the block traversal used by PCSX2 ``HashTextureLevel``.

        This is for the full, block-aligned textures accepted by
        :meth:`reconstruct`; region and partial-block expansion are separate.
        """

        if width <= 0 or height <= 0:
            raise ValueError("texture dimensions must be positive")
        page_mask_x = (1 << (self.page_shift_x - self.block_shift_x)) - 1
        page_mask_y = (1 << (self.page_shift_y - self.block_shift_y)) - 1
        bw_pages = bw >> (self.page_shift_x - 6)
        base_bp = bp
        current_bp = bp
        block_x = 0
        result: list[int] = []
        for block_y in range((height + self.block_h - 1) // self.block_h):
            if block_y:
                if not (block_y & page_mask_y):
                    base_bp += 32 * bw_pages
                block_x = 0
                current_bp = base_bp
            for _ in range((width + self.block_w - 1) // self.block_w):
                value = self.bt[block_y % self.bt.shape[0], block_x % self.bt.shape[1]]
                result.append((current_bp + int(value)) % GS_MAX_BLOCKS)
                block_x += 1
                if not (block_x & page_mask_x):
                    current_bp += 32
        return result

    def reconstruct(self, picture: dict, data: bytes) -> tuple[bytes, np.ndarray, list[int]]:
        """Write a linear indexed image into GS memory and hash its blocks.

        Only full-block, non-region pictures are accepted.  Overlapping GS
        writes and partial blocks require transfer/expansion semantics and are
        rejected instead of being silently guessed.
        """

        psm = picture["psm"]
        if psm == PSMT4:
            layout = GsLayout(4)
            source = _unpack4(data[picture["img_off"]:picture["img_off"] + picture["img_sz"]],
                              picture["w"] * picture["h"])
        elif psm == PSMT8:
            layout = GsLayout(8)
            source = _unpack8(data[picture["img_off"]:picture["img_off"] + picture["img_sz"]],
                              picture["w"] * picture["h"])
        else:
            raise UnsupportedError(f"GS block hashing is implemented only for PSMT4/PSMT8, got PSM {psm}")
        if picture["w"] % layout.block_w or picture["h"] % layout.block_h:
            raise UnsupportedError("partial GS blocks require PCSX2's expansion path")
        yy, xx = np.mgrid[0:picture["h"], 0:picture["w"]]
        addresses = layout.pa(xx, yy, picture["tbp0"], picture["tbw"]).ravel()
        if len(np.unique(addresses)) != len(addresses):
            raise UnsupportedError("overlapping GS writes need transfer-order reconstruction")
        if addresses.min() < 0:
            raise DecodeError("negative GS address")
        memory = bytearray(GS_MEMORY_SIZE)
        memory_view = np.frombuffer(memory, dtype=np.uint8)
        if psm == PSMT8:
            if addresses.max() >= GS_MEMORY_SIZE:
                raise DecodeError("GS address outside memory")
            memory_view[addresses] = source
        else:
            if addresses.max() >= GS_MEMORY_SIZE * 2:
                raise DecodeError("GS nibble address outside memory")
            byte_addresses = addresses >> 1
            even = (addresses & 1) == 0
            memory_view[byte_addresses[even]] |= source[even]
            memory_view[byte_addresses[~even]] |= source[~even] << 4
        blocks = layout.block_numbers(picture["w"], picture["h"], picture["tbp0"], picture["tbw"])
        if any((n + 1) * GS_BLOCK_SIZE > GS_MEMORY_SIZE for n in blocks):
            raise DecodeError("GS block outside memory")
        stream = b"".join(memory[n * GS_BLOCK_SIZE:(n + 1) * GS_BLOCK_SIZE] for n in blocks)
        return stream, memory_view, blocks


def _unpack8(raw: bytes, count: int) -> np.ndarray:
    if len(raw) < count:
        raise DecodeError(f"short 8-bit image: {len(raw)} < {count}")
    return np.frombuffer(raw, dtype=np.uint8, count=count).copy()


def _unpack4(raw: bytes, count: int) -> np.ndarray:
    if len(raw) * 2 < count:
        raise DecodeError(f"short 4-bit image: {len(raw) * 2} < {count}")
    values = np.frombuffer(raw, dtype=np.uint8)
    return ((values[:, None] >> np.array([0, 4], dtype=np.uint8)) & 15).reshape(-1)[:count].copy()


def indexed_indices(picture: dict, data: bytes) -> np.ndarray:
    """Decode a linear PSMT4/PSMT8 index stream to an ``(h, w)`` array."""

    if picture["psm"] == PSMT4:
        indices = _unpack4(data[picture["img_off"]:picture["img_off"] + picture["img_sz"]],
                           picture["w"] * picture["h"])
    elif picture["psm"] == PSMT8:
        indices = _unpack8(data[picture["img_off"]:picture["img_off"] + picture["img_sz"]],
                           picture["w"] * picture["h"])
    else:
        raise UnsupportedError(f"indexed preview requires PSMT4/PSMT8, got PSM {picture['psm']}")
    return indices.reshape(picture["h"], picture["w"])


def expand16(values: np.ndarray, alpha: AlphaMode = AlphaMode()) -> np.ndarray:
    """Expand little-endian ABGR1555 values using explicit TEXA semantics."""

    values = np.asarray(values, dtype=np.uint32)
    red = (values & 0x1F) << 3
    green = ((values >> 5) & 0x1F) << 3
    blue = ((values >> 10) & 0x1F) << 3
    alpha_values = np.where(
        (values & 0x8000) != 0,
        alpha.ta1,
        np.where((alpha.aem == 0) | (values != 0), alpha.ta0, 0),
    ).astype(np.uint32)
    return np.stack((red, green, blue, alpha_values), axis=-1).astype(np.uint8)


def tested_t32_permutation() -> np.ndarray:
    """Return the raw-u32 permutation used by the selected control cases.

    This is a candidate reproduction, not a general CSM1/CSM2 claim.  Callers
    must name it explicitly when using a different palette convention.
    """

    indices = np.arange(256, dtype=np.int64)
    return (indices & 0xE7) | ((indices & 0x08) << 1) | ((indices & 0x10) >> 1)


def _clut_permutation(name: str | None, entries: int, clut_type: int) -> np.ndarray:
    if name == "none":
        return np.arange(entries, dtype=np.int64)
    if name is None:
        if clut_type == 1:
            # Raw 16-bit units are the candidate form used by the controls.
            return np.arange(entries, dtype=np.int64)
        if entries == 256:
            # Preserve the control-tested candidate as the default for 256
            # entry T32 palettes; callers can select ``none`` for raw words.
            return tested_t32_permutation()
        raise UnsupportedError("a T32 palette permutation must be selected explicitly")
    if name == "tested-256":
        if entries != 256 or clut_type != 3:
            raise UnsupportedError("tested-256 permutation requires a 256-entry T32 CLUT")
        return tested_t32_permutation()
    if name == "pcsx2-t32i4":
        if entries != 16 or clut_type != 3:
            raise UnsupportedError("PCSX2 T32I4 table requires a 16-entry T32 CLUT")
        return np.asarray(CLUT_T32_I4, dtype=np.int64)
    if name == "pcsx2-t16i4":
        if entries != 16 or clut_type != 1:
            raise UnsupportedError("PCSX2 T16I4 table requires a 16-entry T16 CLUT")
        return np.asarray(CLUT_T16_I4, dtype=np.int64)
    if name == "pcsx2-t16i8":
        if entries != 32 or clut_type != 1:
            raise UnsupportedError("PCSX2 T16I8 table requires a 32-entry T16 CLUT")
        return np.asarray(CLUT_T16_I8, dtype=np.int64)
    # The source table has 128 entries and is not silently applied to 256.
    if name == "pcsx2-t32i8":
        raise UnsupportedError("PCSX2 T32I8 table has 128 entries; explicit layout required")
    raise UnsupportedError(f"unknown CLUT permutation: {name}")


def palette_rgba(picture: dict, data: bytes, unit: int = 0,
                 alpha: AlphaMode = AlphaMode(), entries: int | None = None,
                 permutation: str | None = None) -> np.ndarray:
    """Select and expand one explicitly identified CLUT unit.

    ``picture`` is the picture containing the palette, which may be different
    from the picture containing the indices.  ``entries`` and ``permutation``
    are available for candidates which need an explicit format decision.
    No association between the two pictures is inferred here.
    """

    if unit < 0:
        raise ValueError("palette unit must be nonnegative")
    clut_type = picture["clut_type"]
    if entries is None:
        if clut_type not in (1, 3):
            raise UnsupportedError(f"unsupported CLUT type: {clut_type}")
        entries = 16 if picture["psm"] == PSMT4 else 256 if picture["psm"] == PSMT8 else 0
        if entries == 0:
            raise UnsupportedError("specify CLUT entry count for this picture format")
    if entries not in (16, 32, 256):
        raise UnsupportedError(f"unsupported CLUT entry count: {entries}")
    entry_size = 2 if clut_type == 1 else 4 if clut_type == 3 else 0
    if entry_size == 0:
        raise UnsupportedError(f"unsupported CLUT type: {clut_type}")
    raw = data[picture["clut_off"]:picture["clut_off"] + picture["clut_sz"]]
    start = unit * entries
    stop = start + entries
    if stop * entry_size > len(raw):
        raise DecodeError(f"palette unit {unit} is outside the CLUT")
    if clut_type == 1:
        values = np.frombuffer(raw, dtype="<u2", count=entries, offset=start * 2).copy()
        values = values[_clut_permutation(permutation, entries, clut_type)]
        return expand16(values, alpha)
    values = np.frombuffer(raw, dtype="<u4", count=entries, offset=start * 4).copy()
    values = values[_clut_permutation(permutation, entries, clut_type)]
    return values.astype("<u4").view(np.uint8).reshape(entries, 4).copy()


def decode_indexed(image_picture: dict, image_data: bytes, palette_picture: dict | None = None,
                   palette_data: bytes | None = None, unit: int = 0,
                   alpha: AlphaMode = AlphaMode(), entries: int | None = None,
                   permutation: str | None = None) -> np.ndarray:
    """Return an RGBA candidate image using an explicitly selected palette."""

    if palette_picture is None:
        palette_picture = image_picture
    if palette_data is None:
        palette_data = image_data
    indices = indexed_indices(image_picture, image_data)
    palette = palette_rgba(palette_picture, palette_data, unit=unit, alpha=alpha,
                           entries=entries, permutation=permutation)
    if int(indices.max(initial=0)) >= len(palette):
        raise DecodeError("image index exceeds selected palette")
    return palette[indices]


def gs_hash(picture: dict, data: bytes) -> str:
    """Return a PCSX2-style block hash for a supported full-block picture."""

    if picture["psm"] not in (PSMT4, PSMT8):
        raise UnsupportedError(f"GS hash is not implemented for PSM {picture['psm']}")
    layout = GsLayout(4 if picture["psm"] == PSMT4 else 8)
    stream, _memory, _blocks = layout.reconstruct(picture, data)
    # PCSX2 uses %PRIx64: leading zeroes are not padded in names.
    return f"{xxhash.xxh3_64(stream).intdigest():x}"


def palette_hash(picture: dict, data: bytes, unit: int = 0,
                 alpha: AlphaMode = AlphaMode(), entries: int | None = None,
                 permutation: str | None = None) -> str:
    """Hash the selected expanded palette as PCSX2 does for replacements."""

    palette = palette_rgba(picture, data, unit=unit, alpha=alpha,
                           entries=entries, permutation=permutation)
    packed = np.ascontiguousarray(palette, dtype=np.uint8).view("<u4").tobytes()
    return f"{xxhash.xxh3_64(packed).intdigest():x}"


def replacement_bits(picture: dict, unused0: int = 0,
                     alpha: AlphaMode | None = None) -> int:
    """Encode PSM/TW/TH and optional alpha fields for replacement names.

    PCSX2 v2.9.144 calls bit 14 ``unused0`` and clears it.  Older dumps used
    this field for TCC; it is not an alpha flag.  Alpha is only encoded when
    explicitly supplied, because runtime TEXA state is not present in TIM2.
    """

    bits = picture["psm"] | (picture["tw"] << 6) | (picture["th"] << 10) | ((unused0 & 1) << 14)
    if alpha is not None:
        bits |= alpha.ta0 << 15
        bits |= alpha.aem << 23
        bits |= alpha.ta1 << 24
    return bits


def replacement_name(tex0_hash: str, clut_hash: str | None, picture: dict,
                     unused0: int = 0, alpha: AlphaMode | None = None) -> str:
    """Return a PCSX2-compatible replacement/dump filename.

    Hashes use ``%PRIx64`` formatting (no leading zeroes), while the final
    32-bit field is eight hexadecimal digits.  Pass ``unused0=1`` only when
    reproducing an older dump whose TCC bit was set; current PCSX2 clears it.
    """

    tex0_hash = f"{int(tex0_hash, 16):x}"
    bits = f"{replacement_bits(picture, unused0, alpha):08x}"
    if clut_hash is None:
        return f"{tex0_hash}-{bits}.png"
    clut_hash = f"{int(clut_hash, 16):x}"
    return f"{tex0_hash}-{clut_hash}-{bits}.png"


def _catalog_defaults() -> tuple[list[str], list[str], dict[str, str]]:
    raw = ["KvMData.bin", "jtim.bin", "MtV_Item.BIN", "op0.bin", "MtV_ProS.BIN",
           "SLPS_258.87", "mapname.bin", "srvc.bin"]
    wrapped = ["MtV_BGc.bin", "MtV_ProP.BIN", "NisVData.bin", "HSFC.BIN", "stage.bin",
               "compdata.bn", "MtVZknKW.bin", "MtVZknPt.bin", "MtVZknRt.bin"]
    sized = {"tbg.bin": "tbgsize.bin", "trb.bin": "trbsize.bin", "tci.bin": "tcisize.bin",
             "tici.bin": "ticisize.bin", "twp.bin": "twpsize.bin"}
    return raw, wrapped, sized


def catalog(input_dir: Path) -> dict:
    """Build the same structural catalog scope as the earlier probe.

    Additional raw scans are intentionally not mixed into this baseline.
    The result describes structure only; it does not validate decoding or
    runtime palette associations.
    """

    raw, wrapped, sized = _catalog_defaults()
    pictures: list[dict] = []
    errors: list[dict] = []
    counts: dict[str, int] = {}
    for name in raw:
        path = input_dir / name
        if not path.exists():
            continue
        found = find_tim2(path.read_bytes(), name)
        pictures.extend(found)
        counts[name] = len(found)
    for name in wrapped:
        path = input_dir / name
        if not path.exists():
            continue
        data = path.read_bytes()
        count = 0
        for record in iter_banlz_records(data):
            if "error" in record:
                errors.append({"source": name, **record})
                continue
            found = find_tim2(record["stream"], name, record["record"], record["container_off"])
            pictures.extend(found)
            count += len(found)
        counts[name] = count
    for name, size_name in sized.items():
        path = input_dir / name
        size_path = input_dir / size_name
        if not path.exists() or not size_path.exists():
            continue
        data = path.read_bytes()
        size_data = size_path.read_bytes()
        expected = struct.unpack(f"<{len(size_data) // 4}I", size_data)
        count = 0
        for record in iter_banlz_records(data, expected):
            if "error" in record:
                errors.append({"source": name, **record})
                continue
            found = find_tim2(record["stream"], name, record["record"], record["container_off"])
            pictures.extend(found)
            count += len(found)
        counts[name] = count
    return {"pictures": pictures, "errors": errors,
            "summary": {"pictures": len(pictures), "by_source": counts,
                        "errors": len(errors),
                        "note": "structural catalog only; palette/runtime associations are not validated"}}


def _picture_at(source: Path, offset: int, picture_index: int) -> tuple[bytes, dict]:
    data = source.read_bytes()
    pictures = parse_tim2(data, offset)
    if not 0 <= picture_index < len(pictures):
        raise TIM2Error(f"picture index {picture_index} outside {len(pictures)} pictures")
    return data, pictures[picture_index]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    cat = sub.add_parser("catalog", help="write a structural TIM2 catalog")
    cat.add_argument("--input-dir", type=Path, required=True)
    cat.add_argument("--output", type=Path, required=True)
    preview = sub.add_parser("preview", help="decode one indexed TIM2 picture to PNG")
    preview.add_argument("--source", type=Path, required=True)
    preview.add_argument("--offset", type=lambda x: int(x, 0), required=True)
    preview.add_argument("--picture", type=int, default=0)
    preview.add_argument("--palette-source", type=Path)
    preview.add_argument("--palette-offset", type=lambda x: int(x, 0))
    preview.add_argument("--palette-picture", type=int, default=0)
    preview.add_argument("--palette-unit", type=int, default=0)
    preview.add_argument("--palette-entries", type=int, choices=(16, 32, 256))
    preview.add_argument("--palette-permutation", choices=("default", "none", "tested-256", "pcsx2-t32i4", "pcsx2-t16i4", "pcsx2-t16i8", "pcsx2-t32i8"))
    preview.add_argument("--alpha-ta0", type=int, default=128)
    preview.add_argument("--alpha-ta1", type=int, default=128)
    preview.add_argument("--alpha-aem", type=int, choices=(0, 1), default=0)
    preview.add_argument("--output", type=Path, required=True)
    hash_parser = sub.add_parser("hash", help="calculate separate TEX0 and optional CLUT hashes")
    hash_parser.add_argument("--source", type=Path, required=True)
    hash_parser.add_argument("--offset", type=lambda x: int(x, 0), required=True)
    hash_parser.add_argument("--picture", type=int, default=0)
    hash_parser.add_argument("--palette-source", type=Path)
    hash_parser.add_argument("--palette-offset", type=lambda x: int(x, 0))
    hash_parser.add_argument("--palette-picture", type=int, default=0)
    hash_parser.add_argument("--palette-unit", type=int, default=0)
    hash_parser.add_argument("--palette-entries", type=int, choices=(16, 32, 256))
    hash_parser.add_argument("--palette-permutation", choices=("default", "none", "tested-256", "pcsx2-t32i4", "pcsx2-t16i4", "pcsx2-t16i8", "pcsx2-t32i8"))
    hash_parser.add_argument("--alpha-ta0", type=int, default=128)
    hash_parser.add_argument("--alpha-ta1", type=int, default=128)
    hash_parser.add_argument("--alpha-aem", type=int, choices=(0, 1), default=0)
    args = parser.parse_args(argv)
    try:
        if args.command == "catalog":
            result = catalog(args.input_dir)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(result["summary"], ensure_ascii=False))
            return 0 if not result["errors"] else 2
        data, picture = _picture_at(args.source, args.offset, args.picture)
        palette_picture = picture
        palette_data = data
        if args.palette_source is not None or args.palette_offset is not None:
            if args.palette_source is None or args.palette_offset is None:
                raise TIM2Error("--palette-source and --palette-offset must be supplied together")
            palette_data, palette_picture = _picture_at(args.palette_source, args.palette_offset, args.palette_picture)
        alpha = AlphaMode(args.alpha_ta0, args.alpha_ta1, args.alpha_aem)
        permutation = None if getattr(args, "palette_permutation", "default") == "default" else getattr(args, "palette_permutation", None)
        if args.command == "preview":
            image = decode_indexed(picture, data, palette_picture, palette_data,
                                   unit=args.palette_unit, alpha=alpha,
                                   entries=args.palette_entries, permutation=permutation)
            from PIL import Image
            args.output.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(image, "RGBA").save(args.output)
            print(f"wrote {args.output} ({picture['w']}x{picture['h']}, PSM {picture['psm']}; candidate palette/TEXA assumptions)")
            return 0
        result = {"source": str(args.source), "tim2_offset": args.offset,
                  "picture": picture["pic_index"], "psm": picture["psm"],
                  "dimensions": [picture["w"], picture["h"]],
                  "tex0_hash": gs_hash(picture, data),
                  "alpha_assumption": [alpha.ta0, alpha.ta1, alpha.aem]}
        if args.palette_source is not None:
            result["palette"] = {
                "source": str(args.palette_source), "tim2_offset": args.palette_offset,
                "picture": palette_picture["pic_index"], "unit": args.palette_unit,
                "hash": palette_hash(palette_picture, palette_data, unit=args.palette_unit,
                                     alpha=alpha, entries=args.palette_entries, permutation=permutation),
            }
            result["replacement_name_current"] = replacement_name(
                result["tex0_hash"], result["palette"]["hash"], picture)
            result["replacement_name_old_dump"] = replacement_name(
                result["tex0_hash"], result["palette"]["hash"], picture, unused0=1)
        else:
            result["replacement_name_current"] = replacement_name(result["tex0_hash"], None, picture)
            result["replacement_name_old_dump"] = replacement_name(result["tex0_hash"], None, picture, unused0=1)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (TIM2Error, DecodeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
