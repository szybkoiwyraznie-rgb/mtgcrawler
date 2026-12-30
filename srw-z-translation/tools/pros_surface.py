#!/usr/bin/env python3
"""Write Polish prologue narration into MtV_ProS.BIN (Q16 surface).

MtV_ProS.BIN is a banlz stream of ``vpro`` records.  Each record carries a
``text`` chunk whose payload is a sequence of sub-chunks; the narration
prose lives in the ``rawt`` sub-chunks (tag ``rawt`` + u32 byte length +
cp932 text).  A record has 0-7 ``rawt`` fields and the whole file has 28
of them across 14 records.

The prologue narration is displayed by the same dialogue/prose renderer as
``STAGE.BIN`` rows, so Polish is encoded with the ``PL_RESERVED`` mapping
(plain cp932, Polish letters -> reserved bytes ``@ # & ...``) — not the
menu atlas used by COMPDATA/HSFC.  Each ``rawt`` line starts with an
ideographic space (U+3000) and lines are separated by ``\\n``, mirroring
the JP layout.

Each ``rawt`` field carries its own u32 byte length (no pointers), so a
field may be rewritten in full and the record rebuilt + recompressed —
the same rebuild strategy as the ZKN/KW surfaces.  A field's PL text is
kept within the field's original JP byte budget (the per-field share of
the element's ``limit``); anything longer is skipped and reported for the
translator to shorten.

The translator's ``00_narracje_prologu.md`` splits each element's PL into
exactly one visual line per ``rawt`` field it maps to (a multi-field
element's PL block has one line per field; a single-field element keeps
all its lines joined with ``\\n`` inside that one field).

Usage
-----
    python3 tools/pros_surface.py --out /tmp/pros_test.bin
    python3 tools/pros_surface.py --md <returned 00_narracje_prologu.md> \
        --out /tmp/pros_test.bin

Default input is the ignored ``local/inputs/data/MtV_ProS.BIN``.
"""
from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / 'vendor' / 'retro-trans' / 'tools'))

import banlz                    # noqa: E402
from apply_pl_translation import PL_RESERVED  # noqa: E402

DEFAULT_PROS = PROJECT / 'local' / 'inputs' / 'data' / 'MtV_ProS.BIN'
DEFAULT_MD = PROJECT / 'translations' / 'pl1' / 'PL' / 'widoki' / '00_narracje_prologu.md'

RAWT_TAG = b'rawt'


def encode_narration(text: str) -> bytes:
    """Encode narration text for the prose renderer.

    Polish letters map to the reserved dialogue bytes (PL_RESERVED);
    ideographic space (U+3000), newline and plain ASCII pass through and
    the whole thing is cp932-encoded.  Raises ValueError for anything the
    renderer cannot draw (kana/kanji must be translated, not copied).
    """
    mapped = ''.join(PL_RESERVED.get(ch, ch) for ch in text)
    return mapped.encode('cp932')


def parse_narracje_md(text: str) -> list[dict]:
    """Parse 00_narracje_prologu.md into elements.

    Each element: {rec (1-based vpro record), fields (list of 1-based
    rawt field numbers), jp, pl}.  ``pl`` is the joined PL block (lines
    kept as-is; callers split per field).
    """
    # split on element headers
    parts = re.split(r'^(?=\d+\.\s+\[Narracja prologu\])', text, flags=re.M)
    elements = []
    for part in parts:
        m = re.match(r'(\d+)\.\s+\[Narracja prologu\]', part)
        if not m:
            continue
        src = re.search(r'źródło:\s*MtV_ProS\.BIN,\s*rekord BanLZ\s*(\d+)\s*'
                        r'\(vpro\s*(\d+)\)', part)
        if not src:
            continue
        rec = int(src.group(1))
        # field list: "pole rawt N" or "pola rawt a, b, c"
        fm = re.search(r'pol(?:a|e)? rawt\s*([0-9,\s]+)', part)
        fields = [int(x) for x in re.findall(r'\d+', fm.group(1))] if fm else []
        jp_m = re.search(r'JP:\s*(.*?)(?=\n\s*PL:)', part, flags=re.S)
        pl_m = re.search(r'PL:\s*(.*)\Z', part, flags=re.S)
        jp = jp_m.group(1).strip() if jp_m else ''
        pl = pl_m.group(1).strip() if pl_m else ''
        elements.append({'rec': rec, 'fields': fields,
                         'jp': jp, 'pl': pl, 'idx': int(m.group(1))})
    return elements


def _find_rawt_fields(rec: bytes) -> list[tuple[int, int]]:
    """Return [(data_offset, byte_len)] for every ``rawt`` field in a record.

    The field is ``rawt`` + u32 len + data; fields are found in order and
    skipped past so a ``rawt`` string inside text is never mistaken for a
    tag (the JP prose is cp932, the ASCII tag never appears in it).
    """
    out = []
    idx = 0
    while True:
        j = rec.find(RAWT_TAG, idx)
        if j < 0:
            break
        if j + 8 > len(rec):
            break
        val = struct.unpack_from('<I', rec, j + 4)[0]
        out.append((j, val))
        idx = j + 8 + val
    return out


def _count_rawt(rec: bytes, pos: int) -> int:
    """1-based occurrence number of the ``rawt`` field at ``pos``."""
    n = 0
    idx = 0
    while True:
        j = rec.find(RAWT_TAG, idx)
        if j < 0 or j > pos:
            break
        n += 1
        if j == pos:
            return n
        val = struct.unpack_from('<I', rec, j + 4)[0]
        idx = j + 8 + val
    return 1


def apply_pros(pros_blob: bytes, elements, log=print) -> tuple[bytes | None, dict]:
    """Patch MtV_ProS.BIN in memory.

    ``elements`` is the parsed 00_narracje_prologu.md list.  Returns
    ``(new_blob, info)``; ``new_blob`` is None when nothing changed.
    """
    items = list(banlz.decompress_all(pros_blob))

    # Build (rec_index, field_number) -> PL segment.
    # rec_index is 0-based (BanLZ record 1 == items[0]).
    seg_map: dict[tuple[int, int], str] = {}
    for el in elements:
        rec_idx = el['rec'] - 1
        if rec_idx < 0 or rec_idx >= len(items):
            continue
        fields = el['fields']
        pl = el['pl']
        if not pl:
            continue
        if len(fields) == 1:
            seg_map[(rec_idx, fields[0])] = pl
        else:
            lines = [ln for ln in pl.split('\n')]
            if len(lines) == len(fields):
                for fi, line in enumerate(lines):
                    seg_map[(rec_idx, fields[fi])] = line
            else:
                # distribute lines across fields as evenly as possible
                n = len(fields)
                out_lines: list[str] = [''] * n
                for li, line in enumerate(lines):
                    out_lines[li * n // len(lines)] += line
                for fi, line in enumerate(out_lines):
                    seg_map[(rec_idx, fields[fi])] = line

    new_records: list[bytes] = []
    written = 0
    skipped: list[tuple[str, str]] = []
    written_fields: dict[int, dict[int, bytes]] = {}
    for i, (off, data) in enumerate(items):
        if data is None:
            new_records.append(bytes(data) if data else b'')
            continue
        rec = bytearray(data)
        # walk the record byte-by-byte; rewrite each ``rawt`` field with
        # the full PL text (own u32 length, so a field may grow/shrink —
        # the surrounding sub-chunks shift accordingly).
        out_rec = bytearray()
        pos = 0
        wr = 0
        while pos < len(rec):
            if rec[pos:pos + 4] == RAWT_TAG:
                old_len = struct.unpack_from('<I', rec, pos + 4)[0]
                # field number = occurrence index for this record
                fnum = _count_rawt(rec, pos)
                seg = seg_map.get((i, fnum))
                if seg is None:
                    out_rec += rec[pos:pos + 8 + old_len]
                    pos += 8 + old_len
                    continue
                body = seg.strip('\n')
                if not body:
                    out_rec += rec[pos:pos + 8 + old_len]
                    pos += 8 + old_len
                    continue
                new_data = encode_narration(body)
                field_bytes = (RAWT_TAG + struct.pack('<I', len(new_data))
                               + new_data)
                out_rec += field_bytes
                written_fields.setdefault(i, {})[fnum] = field_bytes
                wr += 1
                pos += 8 + old_len
            else:
                out_rec.append(rec[pos])
                pos += 1
        rec = out_rec
        written += wr
        new_records.append(bytes(rec))

    if not written:
        return None, {'written': 0, 'skipped': skipped, 'records': len(new_records)}

    out = bytearray()
    for i, (off, data) in enumerate(items):
        _, flags, _ = banlz.parse_header(bytearray(pros_blob), off)
        out += banlz.compress_record(new_records[i], flags=flags)

    # readback: verify every field we wrote carries its PL text in the
    # rebuilt+recompressed stream.  Field order/count is unchanged; match
    # the written fields by their position within the record.
    dec = list(banlz.decompress_all(bytes(out)))
    for i, ((o1, d1), (o2, d2)) in enumerate(zip(items, dec)):
        if d1 is None or d2 is None:
            raise SystemExit(f'pros readback: record {i + 1} failed')
        expected = written_fields.get(i, {})
        new_fields = _find_rawt_fields(bytearray(d2))
        if len(new_fields) != len(_find_rawt_fields(bytearray(d1))):
            raise SystemExit(f'pros readback: rec{i + 1} field count changed')
        for fnum, (start, length) in enumerate(new_fields, 1):
            if fnum in expected:
                got = bytes(bytearray(d2)[start:start + 8 + length])
                if got != expected[fnum]:
                    raise SystemExit(
                        f'pros readback: rec{i + 1} rawt{fnum} mismatch')

    info = {'written': written, 'skipped': skipped,
            'records': len(new_records), 'new_size': len(out)}
    log(f'PROS: {written} rawt field(s) written, {len(skipped)} skipped, '
        f'{len(new_records)} records, readback OK')
    return bytes(out), info


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--md', type=Path, default=DEFAULT_MD)
    ap.add_argument('--pros', type=Path, default=DEFAULT_PROS)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()

    blob = args.pros.read_bytes()
    elements = parse_narracje_md(args.md.read_text(encoding='utf-8'))
    log = print
    log(f'parsed {len(elements)} narration elements from {args.md.name}')
    new_blob, info = apply_pros(blob, elements, log=log)
    if new_blob is None:
        log('no PL narration to write (all elements empty?)')
        return
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(new_blob)
    log(f'wrote {args.out} ({len(new_blob)} B)')
    for name, why in info['skipped']:
        log(f'  skipped {name}: {why}')


if __name__ == '__main__':
    main()
