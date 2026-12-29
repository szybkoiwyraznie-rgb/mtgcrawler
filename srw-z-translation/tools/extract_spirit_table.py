#!/usr/bin/env python3
"""Dump the complete spirit-command / pilot-ability table from SLPS_258.87.

Why this exists: the package kept losing spirit commands because the loader
guessed.  The game does not guess - it reads a record table in the boot ELF
(VA 0x3FA290, stride 0x10, words = [name_va, kanji_va, desc_va, ?]).  This
script reads that table straight out of the executable and writes it as JSON,
so the translator package is completed from data instead of from a
hand-written list of names.

Two sources, both needed:

  * the record table  -> 35 SPIRIT COMMANDS (感応 ... 希望), one flat 7-char
    budget each; the `kanji` word is the band cell (several commands alias
    one cell, so it is NOT a field type test);
  * the skills block (file offsets 0x335E50-0x337740 - offsets, not VAs)
    -> the remaining name+description pairs, i.e. PILOT ABILITIES
    (底力, カウンター ...), 10-char budget.  A pair counts only when its
    description really is a sentence (ends with `。`); without that test the
    block's alias entries (強化人間 -> "ニュータイプ（Ｘ）") would ship a name
    as if it were a description.

Input : the extracted boot executable, usually `SLPS_258.87`
        (from the ISO: SYSTEM.CNF -> BOOT2 = cdrom0:\\SLPS_258.87;1).
        The unpacked ISO is on Drive: SRW/SRWZ/rozpakowane ISO/
Output: `build/spirit_table.json` (a few kB) with, per row:
        name / kanji / description (Japanese), addresses, kind.

Usage:
    python3 tools/extract_spirit_table.py /path/to/SLPS_258.87
    python3 tools/extract_spirit_table.py /path/to/SLPS_258.87 --out build/spirit_table.json
    python3 tools/extract_spirit_table.py --self-test        # no game file needed

The JSON is what `tools/add_spirits_to_package.py` consumes; it contains no
game code, only the short Japanese strings the game shows on screen.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_translator_package as btp  # noqa: E402

OUT_DEFAULT = Path('build/spirit_table.json')


def collect(raw: bytes) -> list[dict]:
    """Spirit commands from the record table + pilot abilities from the block."""
    commands = btp.load_spirit_table(raw)
    used = {c['name'] for c in commands} | {c['text'] for c in commands}
    abilities = []
    for row in btp._scan_spirit_block(raw):
        if row['name'] in used or row['text'] in used:
            continue
        if not row['text'].rstrip().endswith('。'):   # alias entry, not a desc
            continue
        used.add(row['name'])
        abilities.append(dict(row, kind='ability'))
    rows = commands + abilities
    for i, row in enumerate(rows):
        row['index'] = i
    return rows


def build_payload(path: Path, raw: bytes, rows: list[dict]) -> dict:
    return {
        'source': path.name,
        'source_bytes': len(raw),
        'table_va': f'0x{btp.SPIRIT_TABLE_VA:08X}',
        'stride': btp.SPIRIT_TABLE_STRIDE,
        'rows': rows,
        'counts': {
            'rows': len(rows),
            'spirit': sum(r['kind'] == 'spirit' for r in rows),
            'ability': sum(r['kind'] == 'ability' for r in rows),
        },
    }


def self_test() -> int:
    """Synthetic executable: two record rows plus one block pair."""
    import struct
    raw = bytearray(0x400000)

    def put(va, text):
        off = va - btp.VBASE + btp.FOFF
        enc = text.encode('cp932') + b'\x00'
        raw[off:off + len(enc)] = enc

    # record table: one placeholder row, two real commands (strings at 0x43xxxx,
    # which is where the real table keeps them - NOT in the 0x33xxxx block)
    base = btp.SPIRIT_TABLE_VA - btp.VBASE + btp.FOFF
    put(0x4352E8, '熱血')
    put(0x4352F0, '熱')
    put(0x435300, '一度だけ敵に与えるダメージが２倍になる。')
    put(0x435350, '必中')
    put(0x435360, '１ターンの間、命中率が１００％になる。')
    put(0x435400, '－－')
    put(0x435420, '－')
    struct.pack_into('<4I', raw, base, 0x435400, 0x435420, 0x435420, 0)
    struct.pack_into('<4I', raw, base + 0x10, 0x4352E8, 0x4352F0, 0x435300, 0)
    struct.pack_into('<4I', raw, base + 0x20, 0x435350, 0, 0x435360, 0)

    # skills block: file OFFSETS, not VAs (that is how the real block works)
    def put_off(off, text):
        enc = text.encode('cp932') + b'\x00'
        raw[off:off + len(enc)] = enc

    put_off(0x335EF0, '底力')
    put_off(0x335F68, 'ＨＰの減少に応じて命中率が上昇する。')
    put_off(0x336998, '強化人間')
    put_off(0x3369d0, 'ニュータイプ（Ｘ）')

    rows = collect(bytes(raw))
    names = [r['name'] for r in rows]
    assert names[:2] == ['熱血', '必中'], names          # placeholder skipped
    assert rows[0]['kind'] == 'spirit' and rows[0]['kanji'] == '熱'
    assert '底力' in names, names                        # ability from the block
    assert '強化人間' not in names, names                # alias, not a pair
    assert all(r['kind'] in ('spirit', 'ability') for r in rows)
    print('self-test OK: 2 spirit commands + 1 ability, alias row skipped')
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('slps', nargs='?', type=Path,
                    help='SLPS_258.87 (from the unpacked ISO on Drive: '
                         'SRW/SRWZ/rozpakowane ISO/)')
    ap.add_argument('--out', type=Path, default=OUT_DEFAULT)
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.slps:
        ap.error('give the path to SLPS_258.87 (a cold ISO is not enough)')
    raw = args.slps.read_bytes()
    need = btp.SPIRIT_TABLE_VA - btp.VBASE + btp.FOFF + btp.SPIRIT_TABLE_STRIDE
    if len(raw) < need:
        print(f'{args.slps}: too small ({len(raw)} B) - not the boot ELF?',
              file=sys.stderr)
        return 2

    rows = collect(raw)
    if not rows:
        print('no rows at the spirit table - wrong file, or a relocated ELF?',
              file=sys.stderr)
        return 1

    payload = build_payload(args.slps, raw, rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n',
                        encoding='utf-8')

    print(f'{len(rows)} rows  ({payload["counts"]["spirit"]} spirit commands, '
          f'{payload["counts"]["ability"]} abilities) -> {args.out}')
    for r in rows:
        mark = 'D' if r['kind'] == 'spirit' else ' '
        print(f'  {r["index"]:2d} {mark} {r["name"]:<14} {r["text"][:44]}')
    print('\nNext: python3 tools/add_spirits_to_package.py '
          f'--json {args.out} --write')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
