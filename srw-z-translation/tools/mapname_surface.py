#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MAPNAME.BIN surface — write Polish map names in place.

MAP/MAPNAME.BIN is 195 fixed 256-byte records, one map name each:
NUL-terminated CP932 at the record start, no pointers, no repack.  A
Polish name is menu-encoded (private atlas codes for Polish letters,
fullwidth forms for the menu reader's control codes, see
:func:`apply_pl_robots.encode_menu`) and written into the record; the
record is 256 B so there is always room — the write is in place and the
file size never changes.

Entries whose JP text is not found in any record are reported.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

from apply_pl_robots import encode_menu  # noqa: E402
import apply_pl_translation as apt  # noqa: E402

STRIDE = 256
_WS = re.compile(r'[\s　]+')


def _norm(text: str) -> str:
    return _WS.sub('', text)


def apply_mapname(mapname_blob: bytes, entries, log=print):
    """Patch MAPNAME.BIN in memory.

    ``entries`` is a list of ``(jp_text, pl_text, source)``.
    Returns ``(new_blob, info)``; ``new_blob`` is None when nothing
    changed.
    """
    out = bytearray(mapname_blob)
    # map normalized JP name -> record index
    by_name: dict[str, int] = {}
    for i in range(len(out) // STRIDE):
        seg = out[i * STRIDE:(i + 1) * STRIDE]
        end = seg.find(b'\x00')
        if end <= 0:
            continue
        try:
            name = seg[:end].decode('cp932')
        except UnicodeDecodeError:
            continue
        by_name.setdefault(_norm(name), i)

    applied = 0
    errors: list[tuple] = []
    for jp, pl, src in entries:
        idx = by_name.get(_norm(jp))
        if idx is None:
            errors.append((jp, src, 'nazwa JP nie w MAPNAME.BIN'))
            continue
        try:
            body = encode_menu(pl)
        except ValueError as exc:
            errors.append((jp, src, f'niekodowalne menu: {exc}'))
            continue
        # The record is 256 B with the name at the start — the field is
        # far larger than the JP string, so the byte budget is the record.
        if len(body) > STRIDE - 1:
            errors.append((jp, src,
                           f'PL dłuższy o {len(body) - (STRIDE - 1)} bajtów '
                           f'niż rekordu ({STRIDE - 1} B)'))
            continue
        out[idx * STRIDE:idx * STRIDE + len(body)] = body
        applied += 1

    # No silent refusal: a missing JP, an unencodeable PL, or a PL that
    # does not fit the 256 B record is a parser error — raised hard.
    if errors:
        for jp, src, why in errors[:20]:
            log(f'  ERROR [{src}] {jp[:40]!r}: {why}')
        raise SystemExit(f'MAPNAME: {len(errors)} parser error(s) — '
                         f'żadna linijka nie została odrzucona, '
                         f'budowa zatrzymana')

    if not applied:
        log(f'MAPNAME: nothing to change ({len(entries)} entries checked)')
        return None, {'applied': 0, 'skipped': []}
    log(f'MAPNAME: {applied} map name(s) written in place, '
        f'size unchanged ({len(out)} B)')
    info = {'applied': applied, 'skipped': []}
    return bytes(out), info


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mapname', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'mapname.bin')
    ap.add_argument('--md', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '11_nazwy_map.md')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    entries = [(e['jp_body'].strip(), e['pl'].strip(), args.md.name)
               for e in apt.parse_md_pl(args.md.read_text(encoding='utf-8'))
               if e.get('pl')]
    print(f'{len(entries)} filled PL map names')
    new, info = apply_mapname(args.mapname.read_bytes(), entries)
    for jp, src, why in info['skipped'][:20]:
        print(f'  skip [{src}] {jp[:40]!r}: {why}')
    if new is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new)
        print(f'wrote {args.out} ({len(new)} B)')
