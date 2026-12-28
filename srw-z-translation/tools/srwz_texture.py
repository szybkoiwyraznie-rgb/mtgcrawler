"""SRW Z TIM2/GS preview and hashing helpers.

This module deliberately separates three things which are often conflated:

* structural TIM2 parsing and BanLZ record traversal;
* decoding a linear indexed image with an explicitly selected palette;
* reconstructing GS blocks and calculating XXH3 texture/palette hashes.

The GS layouts and expanded reads are checked with synthetic scalar
references.  A previous checkpoint also compared selected indexed candidates
with owner-supplied PCSX2 control dumps; that is not proof of runtime TEX0/
TEXA or CLUT association, and it is not a general PS2 texture emulator.
Synthetic coverage includes PSMT4/PSMT8, PSMT8H, PSMT4HL/PSMT4HH (including
PSM 36/44), and direct-color PSMCT16/PSMCT24/PSMCT32.  Runtime regions and
mip chains are not modeled; overlapping transfers and the remaining PSM
variants are deliberately rejected instead of being guessed.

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
        BLOCK_TABLE_4, BLOCK_TABLE_8, BLOCK_TABLE_16, BLOCK_TABLE_32,
        COLUMN_TABLE_4, COLUMN_TABLE_8, COLUMN_TABLE_16, COLUMN_TABLE_32,
        CLUT_T16_I4, CLUT_T16_I8, CLUT_T32_I4, CLUT_T32_I8,
    )
except ImportError:  # pragma: no cover - exercised by the command-line script
    from gs_tables import (
        BLOCK_TABLE_4, BLOCK_TABLE_8, BLOCK_TABLE_16, BLOCK_TABLE_32,
        COLUMN_TABLE_4, COLUMN_TABLE_8, COLUMN_TABLE_16, COLUMN_TABLE_32,
        CLUT_T16_I4, CLUT_T16_I8, CLUT_T32_I4, CLUT_T32_I8,
    )

GS_MEMORY_SIZE = 4 * 1024 * 1024
GS_BLOCK_SIZE = 256
GS_MAX_BLOCKS = GS_MEMORY_SIZE // GS_BLOCK_SIZE
PSMCT32 = 0
PSMCT24 = 1
PSMCT16 = 2
PSMT8 = 19
PSMT4 = 20
PSMT8H = 27
PSMT4HL = 36
PSMT4HH = 44

# PCSX2's PSM metadata for the formats implemented below.  ``layout`` is the
# storage swizzle, ``bits`` is the storage unit, ``palette`` is the CLUT size
# (zero for direct color), and ``fmsk`` is the mask used by HashTextureLevel
# to decide whether expanded pixels must be hashed instead of raw GS blocks.
_FORMAT_INFO = {
    PSMCT32: {"layout": 32, "bits": 32, "palette": 0, "fmsk": 0xFFFFFFFF,
              "block": (8, 8)},
    PSMCT24: {"layout": 32, "bits": 32, "palette": 0, "fmsk": 0x00FFFFFF,
              "block": (8, 8)},
    PSMCT16: {"layout": 16, "bits": 16, "palette": 0, "fmsk": 0x80F8F8F8,
              "block": (16, 8)},
    PSMT8: {"layout": 8, "bits": 8, "palette": 256, "fmsk": 0xFFFFFFFF,
            "block": (16, 16)},
    PSMT4: {"layout": 4, "bits": 4, "palette": 16, "fmsk": 0xFFFFFFFF,
            "block": (32, 16)},
    PSMT8H: {"layout": 32, "bits": 32, "palette": 256, "fmsk": 0xFF000000,
             "block": (8, 8)},
    PSMT4HL: {"layout": 32, "bits": 32, "palette": 16, "fmsk": 0x0F000000,
              "block": (8, 8)},
    PSMT4HH: {"layout": 32, "bits": 32, "palette": 16, "fmsk": 0xF0000000,
              "block": (8, 8)},
}


def format_info(picture: dict) -> dict:
    """Return PCSX2 metadata for a supported PSM, or raise explicitly."""

    try:
        return _FORMAT_INFO[picture["psm"]]
    except KeyError as exc:
        raise UnsupportedError(f"unsupported GS pixel format: PSM {picture.get('psm')}") from exc


_FORMAT_IMAGE_TYPES = {
    PSMCT16: 1,
    PSMCT24: 2,
    PSMCT32: 3,
    PSMT4: 4,
    PSMT4HL: 4,
    PSMT4HH: 4,
    PSMT8: 5,
    PSMT8H: 5,
}


def _image_payload(picture: dict, data: bytes) -> bytes:
    """Return the linear TIM2 payload after checking its declared format.

    Only the base image (TIM2 mip count 1) with a tightly packed linear
    payload is accepted.  Mip chains and CLUT-only records need their own
    layout/transfer handling.  The game catalog uses packed rows with an even
    width for 4-bit images; odd-width 4-bit transfers need a separate
    row-padding/transfer contract, so accepting them as one continuous nibble
    stream would be a guess.
    """

    psm = picture["psm"]
    format_info(picture)
    mip = picture.get("mip", 1)
    if mip != 1:
        raise UnsupportedError(
            f"TIM2 mip count {mip} requires explicit mip/CLUT-only record handling; "
            "only the base image (mip count 1) is supported")
    expected_type = _FORMAT_IMAGE_TYPES[psm]
    if picture.get("img_type", expected_type) != expected_type:
        raise UnsupportedError(
            f"TIM2 img_type {picture.get('img_type')} does not match PSM {psm} "
            f"(expected {expected_type})")
    count = picture["w"] * picture["h"]
    if psm in (PSMT4, PSMT4HL, PSMT4HH):
        if picture["w"] & 1:
            raise UnsupportedError("odd-width 4-bit TIM2 rows require an explicit row-padding contract")
        expected_size = (count + 1) // 2
    elif psm in (PSMT8, PSMT8H):
        expected_size = count
    elif psm == PSMCT16:
        expected_size = count * 2
    elif psm == PSMCT24:
        expected_size = count * 3
    elif psm == PSMCT32:
        expected_size = count * 4
    else:  # pragma: no cover - format_info rejects unknown formats first
        raise UnsupportedError(f"unsupported GS pixel format: PSM {psm}")
    if picture.get("img_sz", expected_size) != expected_size:
        raise DecodeError(
            f"PSM {psm} image size {picture.get('img_sz')} does not match "
            f"{picture['w']}x{picture['h']} payload {expected_size}")
    start = picture["img_off"]
    stop = start + expected_size
    if start < 0 or stop > len(data):
        raise DecodeError("TIM2 image payload is outside the input")
    return data[start:stop]


class TIM2Error(ValueError):
    """A TIM2 header or picture extent is malformed."""


class DecodeError(ValueError):
    """A picture cannot be decoded without additional information."""


class UnsupportedError(DecodeError):
    """The requested format/layout is deliberately not guessed."""


@dataclass(frozen=True)
class AlphaMode:
    """TEXA values used to expand 16-bit and 24-bit colors.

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
    version, fmt, count = struct.unpack_from("<BBH", data, offset + 4)
    if version != 4 or not 1 <= count <= 64:
        raise TIM2Error(f"unsupported TIM2 header version/count: {version}/{count}")
    if fmt != 0:
        raise TIM2Error(f"unsupported TIM2 alignment format: {fmt}")
    pictures: list[dict] = []
    q = offset + 16
    for index in range(count):
        if q + 48 > len(data):
            raise TIM2Error("short picture header")
        total, clut_size, image_size = struct.unpack_from("<III", data, q)
        header_size, clut_count = struct.unpack_from("<HH", data, q + 12)
        pfmt, mip, clut_type, image_type = struct.unpack_from("<BBBB", data, q + 16)
        width, height = struct.unpack_from("<HH", data, q + 20)
        # OpenKh's TM2 MipMap structure is four mip registers plus eight
        # sizes (48 bytes), immediately after the picture header.  Keep the
        # structural offsets correct even though decoding a mip chain remains
        # explicitly unsupported below.
        mip_header_size = 48 if mip > 1 else 0
        required_size = header_size + mip_header_size + image_size + clut_size
        if header_size < 48 or total <= 0 or total < required_size:
            raise TIM2Error(f"invalid picture sizes at {q:#x}")
        if q + total > len(data):
            raise TIM2Error("picture total extent outside input")
        if not (0 < width <= 2048 and 0 < height <= 2048):
            raise TIM2Error(f"invalid dimensions at {q:#x}: {width}x{height}")
        image_offset = q + header_size + mip_header_size
        clut_offset = image_offset + image_size
        if image_offset + image_size > len(data) or clut_offset + clut_size > len(data):
            raise TIM2Error("picture extent outside input")
        tex0 = _u64(data, q + 24)
        picture = {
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
            "fmt": fmt,
            "mip_header_size": mip_header_size,
        }
        if mip > 1:
            picture["miptbp"] = list(struct.unpack_from("<4I", data, q + header_size))
            picture["mip_sizes"] = list(struct.unpack_from("<8I", data, q + header_size + 16))
        pictures.append(picture)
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


def iter_banlz_records(data: bytes, expected_sizes: Sequence[int] | None = None,
                       *, max_output_bytes: int | None = None,
                       max_records: int | None = None) -> Iterator[dict]:
    """Yield sequential BanLZ records, or one error and stop.

    This is deliberately sequential.  Scanning for plausible headers inside a
    corrupt stream can manufacture pictures which are not in the game.  Batch
    extraction supplies resource limits so an arbitrary header cannot request
    an unbounded allocation; the defaults preserve the original API behavior.
    """

    banlz = _banlz_module()
    position = 0
    record = 0
    while position < len(data):
        while position < len(data) and data[position] == 0:
            position += 1
        if position >= len(data):
            return
        if max_records is not None and record >= max_records:
            yield {"error": f"record limit {max_records} reached",
                   "record": record, "container_off": position}
            return
        start = position
        try:
            total, _flags, payload = banlz.parse_header(data, position)
            if total is None:
                return
            if max_output_bytes is not None and total > max_output_bytes:
                raise ValueError(
                    f"BanLZ output {total} exceeds limit {max_output_bytes}"
                )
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
    """PCSX2 GS pixel and block addressing for 4/8/16/32-bit storage.

    Addresses returned by :meth:`pa` are in storage units: nibbles, bytes,
    16-bit words or 32-bit words.  Block numbers are byte-block numbers, as
    used by PCSX2's texture cache.
    """

    def __init__(self, bits: int):
        if bits not in (4, 8, 16, 32):
            raise UnsupportedError(f"GS layout is implemented only for 4/8/16/32-bit storage, got {bits}")
        self.bits = bits
        if bits == 32:
            self.page_w, self.page_h = 64, 32
            self.block_w, self.block_h = 8, 8
            self.bt = np.asarray(BLOCK_TABLE_32, dtype=np.int64)
            self.ct = np.asarray(COLUMN_TABLE_32, dtype=np.int64)
            self.page_shift_x, self.page_shift_y = 6, 5
            self.block_shift_x, self.block_shift_y = 3, 3
            self.row_y = np.zeros(8, dtype=np.int64)
        elif bits == 16:
            self.page_w, self.page_h = 64, 64
            self.block_w, self.block_h = 16, 8
            self.bt = np.asarray(BLOCK_TABLE_16, dtype=np.int64)
            self.ct = np.asarray(COLUMN_TABLE_16, dtype=np.int64)
            self.page_shift_x, self.page_shift_y = 6, 6
            self.block_shift_x, self.block_shift_y = 4, 3
            self.row_y = np.zeros(8, dtype=np.int64)
        elif bits == 8:
            self.page_w, self.page_h = 128, 64
            self.block_w, self.block_h = 16, 16
            self.bt = np.asarray(BLOCK_TABLE_8, dtype=np.int64)
            self.ct = np.asarray(COLUMN_TABLE_8, dtype=np.int64)
            self.page_shift_x, self.page_shift_y = 7, 6
            self.block_shift_x, self.block_shift_y = 4, 4
            self.row_y = np.asarray([0, 0, 2, 2, 2, 2, 0, 0], dtype=np.int64)
        else:
            self.page_w, self.page_h = 128, 128
            self.block_w, self.block_h = 32, 16
            self.bt = np.asarray(BLOCK_TABLE_4, dtype=np.int64)
            self.ct = np.asarray(COLUMN_TABLE_4, dtype=np.int64)
            self.page_shift_x, self.page_shift_y = 7, 7
            self.block_shift_x, self.block_shift_y = 5, 4
            self.row_y = np.asarray([0, 0, 2, 2, 2, 2, 0, 0], dtype=np.int64)
        self.block_size = self.block_w * self.block_h
        self.page_size = self.block_size * self.bt.size
        self.page_mask = self.page_h - 1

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
        # GSOffset returns a u32; retain its wraparound for extreme addresses.
        return (base + row) & 0xFFFFFFFF

    def block_numbers(self, width: int, height: int, bp: int = 0, bw: int = 1) -> list[int]:
        """Return the block traversal used by PCSX2 ``HashTextureLevel``.

        The traversal is used for raw full-block hashes.  Partial-block
        expansion is handled separately by :meth:`reconstruct` and the hash
        caller; runtime regions are not inferred here.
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

    def reconstruct(self, picture: dict, data: bytes, *,
                    allow_partial: bool = False) -> tuple[bytes, np.ndarray, list[int]]:
        """Write a linear TIM2 image into a private GS-memory image.

        The returned block stream is the raw GS-block representation.  The
        caller can instead read expanded pixels from ``memory_view`` when
        PCSX2's ``HashTextureLevel`` requires that representation.  Overlapping
        writes are rejected; partial blocks are accepted only when the caller
        explicitly requests the expansion path.
        """

        psm = picture["psm"]
        info = format_info(picture)
        if self.bits != info["layout"]:
            raise UnsupportedError(f"PSM {psm} requires the {info['layout']}-bit GS layout, not {self.bits}")
        layout = self
        width, height = picture["w"], picture["h"]
        raw = _image_payload(picture, data)
        count = width * height
        if not allow_partial and (width % layout.block_w or height % layout.block_h):
            raise UnsupportedError("partial GS blocks require PCSX2's expansion path")
        if psm in (PSMT4, PSMT4HL, PSMT4HH):
            source = _unpack4(raw, count)
        elif psm in (PSMT8, PSMT8H):
            source = _unpack8(raw, count)
        elif psm == PSMCT16:
            source = _unpack16(raw, count)
        elif psm == PSMCT24:
            source = _unpack24(raw, count)
        elif psm == PSMCT32:
            source = _unpack32(raw, count)
        else:  # format_info normally catches this first.
            raise UnsupportedError(f"unsupported GS pixel format: PSM {psm}")

        yy, xx = np.mgrid[0:height, 0:width]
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
        elif psm == PSMT4:
            if addresses.max() >= GS_MEMORY_SIZE * 2:
                raise DecodeError("GS nibble address outside memory")
            byte_addresses = addresses >> 1
            even = (addresses & 1) == 0
            memory_view[byte_addresses[even]] |= source[even]
            memory_view[byte_addresses[~even]] |= source[~even] << 4
        elif psm == PSMCT16:
            view = np.frombuffer(memory, dtype="<u2")
            if addresses.max() >= view.size:
                raise DecodeError("GS 16-bit address outside memory")
            view[addresses] = source
        elif psm == PSMCT32:
            view = np.frombuffer(memory, dtype="<u4")
            if addresses.max() >= view.size:
                raise DecodeError("GS 32-bit address outside memory")
            view[addresses] = source
        elif psm == PSMCT24:
            view = np.frombuffer(memory, dtype="<u4")
            if addresses.max() >= view.size:
                raise DecodeError("GS 24-bit address outside memory")
            # PS2 PSMCT24 writes preserve the high byte of each GS word.
            view[addresses] = (view[addresses] & 0xFF000000) | (source & 0x00FFFFFF)
        else:
            view = np.frombuffer(memory, dtype="<u4")
            if addresses.max() >= view.size:
                raise DecodeError("GS high-format address outside memory")
            source32 = source.astype(np.uint32)
            if psm == PSMT8H:
                view[addresses] = (view[addresses] & 0x00FFFFFF) | (source32 << 24)
            elif psm == PSMT4HL:
                view[addresses] = (view[addresses] & 0xF0FFFFFF) | ((source32 & 0x0F) << 24)
            elif psm == PSMT4HH:
                view[addresses] = (view[addresses] & 0x0FFFFFFF) | ((source32 & 0x0F) << 28)
            else:  # pragma: no cover - guarded by format_info
                raise UnsupportedError(f"unsupported high format: PSM {psm}")

        blocks = layout.block_numbers(width, height, picture["tbp0"], picture["tbw"])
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


def _unpack16(raw: bytes, count: int) -> np.ndarray:
    if len(raw) < count * 2:
        raise DecodeError(f"short 16-bit image: {len(raw)} < {count * 2}")
    return np.frombuffer(raw, dtype="<u2", count=count).copy()


def _unpack32(raw: bytes, count: int) -> np.ndarray:
    if len(raw) < count * 4:
        raise DecodeError(f"short 32-bit image: {len(raw)} < {count * 4}")
    return np.frombuffer(raw, dtype="<u4", count=count).copy()


def _unpack24(raw: bytes, count: int) -> np.ndarray:
    if len(raw) < count * 3:
        raise DecodeError(f"short 24-bit image: {len(raw)} < {count * 3}")
    values = np.frombuffer(raw, dtype=np.uint8, count=count * 3).reshape(count, 3).astype(np.uint32)
    return values[:, 0] | (values[:, 1] << 8) | (values[:, 2] << 16)


def indexed_indices(picture: dict, data: bytes) -> np.ndarray:
    """Decode a linear indexed TIM2 stream to an ``(h, w)`` array.

    PSMT8H, PSMT4HL and PSMT4HH use the same linear TIM2 index payload as
    their base formats; their different high-bit GS storage is handled only
    during GS reconstruction.
    """

    psm = picture["psm"]
    if psm in (PSMT4, PSMT4HL, PSMT4HH):
        indices = _unpack4(_image_payload(picture, data), picture["w"] * picture["h"])
    elif psm in (PSMT8, PSMT8H):
        indices = _unpack8(_image_payload(picture, data), picture["w"] * picture["h"])
    else:
        raise UnsupportedError(f"indexed preview requires an indexed PSM, got PSM {psm}")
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


def expand24(values: np.ndarray, alpha: AlphaMode = AlphaMode()) -> np.ndarray:
    """Expand packed RGB24 values using PCSX2's TEXA.AEM/TA0 rule."""

    values = np.asarray(values, dtype=np.uint32)
    red = values & 0xFF
    green = (values >> 8) & 0xFF
    blue = (values >> 16) & 0xFF
    alpha_values = np.where((alpha.aem == 0) | (values != 0), alpha.ta0, 0)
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
        entries = format_info(picture)["palette"]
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


def decode_direct(picture: dict, data: bytes, alpha: AlphaMode = AlphaMode()) -> np.ndarray:
    """Decode a direct-color TIM2 picture without inventing a palette."""

    psm = picture["psm"]
    raw = _image_payload(picture, data)
    count = picture["w"] * picture["h"]
    if psm == PSMCT32:
        values = _unpack32(raw, count)
        return values.astype("<u4").view(np.uint8).reshape(picture["h"], picture["w"], 4).copy()
    if psm == PSMCT24:
        return expand24(_unpack24(raw, count), alpha).reshape(picture["h"], picture["w"], 4)
    if psm == PSMCT16:
        return expand16(_unpack16(raw, count), alpha).reshape(picture["h"], picture["w"], 4)
    raise UnsupportedError(f"direct-color preview requires PSMCT32/24/16, got PSM {psm}")


def decode_rgba(image_picture: dict, image_data: bytes, palette_picture: dict | None = None,
                palette_data: bytes | None = None, unit: int = 0,
                alpha: AlphaMode = AlphaMode(), entries: int | None = None,
                permutation: str | None = None) -> np.ndarray:
    """Decode direct color or an explicitly palette-associated indexed image."""

    if image_picture["psm"] in (PSMCT32, PSMCT24, PSMCT16):
        return decode_direct(image_picture, image_data, alpha)
    return decode_indexed(image_picture, image_data, palette_picture, palette_data,
                          unit=unit, alpha=alpha, entries=entries, permutation=permutation)


def _expanded_hash_bytes(picture: dict, memory_view: np.ndarray,
                         alpha: AlphaMode | None) -> bytes:
    """Read the visible pixels in PCSX2's expanded-hash row order."""

    psm = picture["psm"]
    info = format_info(picture)
    layout = GsLayout(info["layout"])
    yy, xx = np.mgrid[0:picture["h"], 0:picture["w"]]
    addresses = layout.pa(xx, yy, picture["tbp0"], picture["tbw"])
    if info["palette"]:
        if psm in (PSMT4, PSMT4HL, PSMT4HH):
            if psm == PSMT4:
                packed = memory_view[addresses >> 1]
                values = np.where((addresses & 1) == 0, packed & 0x0F, (packed >> 4) & 0x0F)
            else:
                words = np.frombuffer(memory_view, dtype="<u4")
                if psm == PSMT4HL:
                    values = (words[addresses] >> 24) & 0x0F
                else:
                    values = (words[addresses] >> 28) & 0x0F
        elif psm == PSMT8:
            values = memory_view[addresses]
        else:  # PSMT8H
            words = np.frombuffer(memory_view, dtype="<u4")
            values = words[addresses] >> 24
        return np.ascontiguousarray(values, dtype=np.uint8).tobytes()

    if psm == PSMCT32:
        words = np.frombuffer(memory_view, dtype="<u4")
        rgba = words[addresses].astype("<u4").view(np.uint8).reshape(picture["h"], picture["w"], 4)
        return np.ascontiguousarray(rgba).tobytes()
    if psm == PSMCT24:
        words = np.frombuffer(memory_view, dtype="<u4")
        if alpha is None:
            raise DecodeError("TEXA is required for PSMCT24 expanded hashing")
        rgba = expand24(words[addresses] & 0x00FFFFFF, alpha)
        return np.ascontiguousarray(rgba).tobytes()
    if psm == PSMCT16:
        words = np.frombuffer(memory_view, dtype="<u2")
        if alpha is None:
            raise DecodeError("TEXA is required for PSMCT16 expanded hashing")
        rgba = expand16(words[addresses], alpha)
        return np.ascontiguousarray(rgba).tobytes()
    raise UnsupportedError(f"expanded hashing is not implemented for PSM {psm}")


def gs_hash(picture: dict, data: bytes, alpha: AlphaMode | None = None) -> str:
    """Return a PCSX2-style TEX0 hash for a supported, full-dimension picture.

    This implements the raw-block and expanded-pixel paths from PCSX2's
    ``HashTextureLevel`` for the formats in ``_FORMAT_INFO``.  Runtime regions
    are not modeled; non-power-of-two or mismatched TIM2/TEX0 dimensions are
    rejected because they need separate transfer/region evidence.  PSMCT16/
    PSMCT24 require an explicit ``AlphaMode`` because their expanded hash
    depends on TEXA.
    """

    psm = picture["psm"]
    info = format_info(picture)
    tw, th = 1 << picture["tw"], 1 << picture["th"]
    if (picture["w"], picture["h"]) != (tw, th):
        raise UnsupportedError(
            f"TIM2 dimensions {picture['w']}x{picture['h']} do not match TEX0 {tw}x{th}; "
            "runtime region/transfer reconstruction is required")
    if psm in (PSMCT16, PSMCT24) and alpha is None:
        raise DecodeError(f"TEXA is required for PSM {psm} hashing")

    block_w, block_h = info["block"]
    expanded = info["fmsk"] != 0xFFFFFFFF or tw < block_w or th < block_h
    # A non-block-aligned full-dimension texture takes PCSX2's expansion path.
    # Only visible pixels are hashed; padding bytes are deliberately excluded.
    layout = GsLayout(info["layout"])
    raw_stream, memory_view, _blocks = layout.reconstruct(picture, data, allow_partial=True)
    stream = _expanded_hash_bytes(picture, memory_view, alpha) if expanded else raw_stream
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
    """Encode PSM/TW/TH and PCSX2's optional TEXA name fields.

    PCSX2 v2.9.144 calls bit 14 ``unused0`` and clears it.  Older dumps used
    this field for TCC; it is not an alpha flag.  ``HashCacheKey::Create``
    retains TEXA only for non-palette formats with ``fmt > 0`` (PSMCT16 and
    PSMCT24 here), so alpha fields stay zero for PSMCT32 and indexed formats.
    Runtime TEXA is never inferred from TIM2.
    """

    bits = picture["psm"] | (picture["tw"] << 6) | (picture["th"] << 10) | ((unused0 & 1) << 14)
    if alpha is not None and picture["psm"] in (PSMCT16, PSMCT24):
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
    A CLUT hash is emitted only for formats which actually have a palette;
    direct-color names do not acquire a spurious CLUT field.
    """

    tex0_hash = f"{int(tex0_hash, 16):x}"
    bits = f"{replacement_bits(picture, unused0, alpha):08x}"
    if clut_hash is not None and not format_info(picture)["palette"]:
        clut_hash = None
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
    preview = sub.add_parser("preview", help="decode one indexed or direct-color TIM2 picture to PNG")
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
        direct_color = picture["psm"] in (PSMCT32, PSMCT24, PSMCT16)
        if direct_color and (args.palette_source is not None or args.palette_offset is not None):
            raise DecodeError("palette arguments are not used for direct-color PSMCT32/24/16")
        if args.command == "preview":
            image = decode_rgba(picture, data, palette_picture, palette_data,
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
                  "tex0_hash": gs_hash(picture, data, alpha=alpha),
                  "alpha_assumption": [alpha.ta0, alpha.ta1, alpha.aem]}
        if args.palette_source is not None:
            result["palette"] = {
                "source": str(args.palette_source), "tim2_offset": args.palette_offset,
                "picture": palette_picture["pic_index"], "unit": args.palette_unit,
                "hash": palette_hash(palette_picture, palette_data, unit=args.palette_unit,
                                     alpha=alpha, entries=args.palette_entries, permutation=permutation),
            }
            result["replacement_name_current"] = replacement_name(
                result["tex0_hash"], result["palette"]["hash"], picture, alpha=alpha)
            result["replacement_name_old_dump"] = replacement_name(
                result["tex0_hash"], result["palette"]["hash"], picture, unused0=1, alpha=alpha)
        else:
            result["replacement_name_current"] = replacement_name(
                result["tex0_hash"], None, picture, alpha=alpha)
            result["replacement_name_old_dump"] = replacement_name(
                result["tex0_hash"], None, picture, unused0=1, alpha=alpha)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (TIM2Error, DecodeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
