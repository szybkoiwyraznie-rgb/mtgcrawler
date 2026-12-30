#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HSFC.BIN surface — write Polish stage synopses.

HSFC.BIN is a banlz archive; record 0 carries the stage synopses as a
sequential list of CP932 lines separated by double NUL (``\\x00\\x00``),
after a 32-byte binary header.  The header's u32 size fields (LE/BE at
offsets 0x0C/0x10) record the size of the region after the header and
must be refreshed when the rebuilt text region changes length.  There
are no pointers into the lines, so lines may change length freely: the
record is rebuilt, recompressed with the greedy banlz encoder and the
ISO member is replaced wholesale by :func:`iso_pack.patch_iso`.

Synopsis lines are menu-encoded (the synopsis screen is a UI surface;
see :func:`apply_pl_robots.encode_menu`).  Lines are matched with
whitespace normalization.  Lines whose JP text is not found are
reported; a line replaced by several different PL texts is refused.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import banlz  # noqa: E402

from apply_pl_robots import encode_menu  # noqa: E402
import apply_pl_translation as apt  # noqa: E402

HEADER = 32
SZ_OFF = 0x0C  # u32 region size (LE and BE at 0x0C/0x10)
_WS = re.compile(r'[\s　]+')


def _norm(text: str) -> str:
    return _WS.sub('', text)


def _split_lines(region: bytes) -> list[bytes]:
    """Split the text region into lines (double-NUL separated)."""
    parts = region.split(b'\x00\x00')
    return [p for p in parts if p]


def apply_hsfc(hsfc_blob: bytes, entries, log=print):
    """Patch HSFC.BIN in memory.

    ``entries`` is a list of ``(jp_text, pl_text, source)`` (the
    10_synopsy.md filled PL lines).  Returns ``(new_blob, info)``;
    ``new_blob`` is None when nothing changed.
    """
    items = list(banlz.decompress_all(hsfc_blob))
    rec_idx = None
    for i, (hdr, data) in enumerate(items):
        if data is not None and len(data) > HEADER + 8:
            rec_idx = i
            break
    if rec_idx is None:
        raise SystemExit('HSFC: no text record found')
    rec = bytearray(items[rec_idx][1])

    region = bytes(rec[HEADER:])
    # The region starts with a zero padding run before the first line;
    # preserve it exactly (the game may scan from a fixed offset).
    nz = next((i for i, b in enumerate(region) if b), len(region))
    prefix = region[:nz]
    lines = _split_lines(region[nz:])
    by_norm: dict[str, list[int]] = {}
    for i, line in enumerate(lines):
        try:
            txt = line.decode('cp932')
        except UnicodeDecodeError:
            continue
        by_norm.setdefault(_norm(txt), []).append(i)

    repl: dict[int, bytes] = {}
    applied = 0
    errors: list[tuple] = []
    for jp, pl, src in entries:
        targets = by_norm.get(_norm(jp))
        if not targets:
            errors.append((jp, src, 'linia JP nie w HSFC.BIN'))
            continue
        try:
            body = encode_menu(pl)
        except ValueError as exc:
            errors.append((jp, src, f'niekodowalne menu: {exc}'))
            continue
        for i in targets:
            if i in repl and repl[i] != body:
                errors.append((jp, src,
                               f'konflikt: linia {i} nadpisana innym PL'))
                continue
            repl[i] = body
            applied += 1

    # No silent refusal: a missing JP, an unencodeable PL, or a conflict
    # is a parser error — raised hard. (HSFC already relocates longer
    # text: the record is rebuilt and recompressed, no byte budget.)
    if errors:
        for jp, src, why in errors[:20]:
            log(f'  ERROR [{src}] {jp[:40]!r}: {why}')
        raise SystemExit(f'HSFC: {len(errors)} parser error(s) — '
                         f'żadna linijka nie została odrzucona, '
                         f'budowa zatrzymana')

    if not repl:
        log(f'HSFC: nothing to change ({len(entries)} entries checked)')
        return None, {'applied': 0, 'skipped': []}

    new_lines = []
    for i, line in enumerate(lines):
        new_lines.append(repl.get(i, line))
    new_region = prefix + b'\x00\x00'.join(new_lines)

    new_rec = bytearray(rec)
    new_rec[HEADER:] = new_region
    # refresh the region-size fields (LE at 0x0C, BE at 0x10)
    new_rec[SZ_OFF:SZ_OFF + 4] = len(new_region).to_bytes(4, 'little')
    new_rec[SZ_OFF + 4:SZ_OFF + 8] = len(new_region).to_bytes(4, 'big')

    out = bytearray(hsfc_blob)
    # replace record rec_idx in the archive: rebuild sequentially
    # (greedy encoder; the member is replaced wholesale by patch_iso)
    seq = bytearray()
    for i, (hdr, data) in enumerate(items):
        if i == rec_idx:
            seq += banlz.compress_record(bytes(new_rec))
        else:
            seq += bytes(out[hdr:items[i + 1][0]] if i + 1 < len(items)
                         else out[hdr:])
    out = seq

    # readback
    chk = list(banlz.decompress_all(bytes(out)))
    if bytes(chk[rec_idx][1]) != bytes(new_rec):
        raise SystemExit('HSFC readback failed after recompress')
    log(f'HSFC: {applied} synopsis line(s) written, region '
        f'{len(region)} -> {len(new_region)} B, readback OK')
    info = {'applied': applied, 'skipped': [],
            'new_size': len(out)}
    return bytes(out), info


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--hsfc', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'HSFC.BIN')
    ap.add_argument('--md', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '10_synopsy.md')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    entries = [(e['jp_body'].strip(), e['pl'].strip(), args.md.name)
               for e in apt.parse_md_pl(args.md.read_text(encoding='utf-8'))
               if e.get('pl')]
    print(f'{len(entries)} filled PL synopsis lines')
    new, info = apply_hsfc(args.hsfc.read_bytes(), entries)
    for jp, src, why in info['skipped'][:20]:
        print(f'  skip [{src}] {jp[:40]!r}: {why}')
    if new is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new)
        print(f'wrote {args.out} ({len(new)} B)')
