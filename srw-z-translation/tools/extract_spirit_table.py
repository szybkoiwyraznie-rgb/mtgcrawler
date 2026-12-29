#!/usr/bin/env python3
"""Dump the complete spirit-command / pilot-ability table from SLPS_258.87.

Why this exists: the package kept losing spirit commands because the loader
guessed.  The game does not guess - it reads a record table in the boot ELF
(VA 0x3FA290, stride 0x10, words = [name_va, kanji_va, desc_va, ?]).  This
script reads that table straight out of the executable and writes it as JSON,
so the translator package can be completed from data instead of from a
hand-written list of names.

Input : the extracted boot executable, usually `SLPS_258.87`
        (from the ISO: SYSTEM.CNF -> BOOT2 = cdrom0:\\SLPS_258.87;1).
Output: `build/spirit_table.json` (a few kB) with, per row:
        name / kanji / description (Japanese), virtual addresses, kind.

`kind` is `spirit` when the row has a one-cell full-width abbreviation in the
spirit band (that is what a spirit command is), `ability` for a pilot skill.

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
import struct
import sys
from pathlib import Path

# VA -> file offset for this flat executable (same mapping the builders use)
VBASE, FOFF = 0x100000, 0x1A80
TABLE_VA = 0x3FA290
STRIDE = 0x10
MAXROWS = 64
STRING_WINDOW = (0x330000, 0x340000)
OUT_DEFAULT = Path('build/spirit_table.json')


def elf_string(raw: bytes, va: int) -> str | None:
    """NUL-terminated cp932 string at `va`; None when implausible."""
    off = va - VBASE + FOFF
    if off < 0 or off >= len(raw):
        return None
    end = raw.find(b'\x00', off)
    if end < 0 or end == off or end - off > 200:
        return None
    try:
        text = raw[off:end].decode('cp932')
    except UnicodeDecodeError:
        return None
    return text if text.strip() else None


def read_table(raw: bytes) -> list[dict]:
    rows, misses = [], 0
    for i in range(MAXROWS):
        off = TABLE_VA - VBASE + FOFF + i * STRIDE
        if off + STRIDE > len(raw):
            break
        name_va, kanji_va, desc_va, extra = struct.unpack_from('<4I', raw, off)
        name = elf_string(raw, name_va)
        desc = elf_string(raw, desc_va)
        if not name or not desc or not (STRING_WINDOW[0] <= name_va < STRING_WINDOW[1]):
            misses += 1
            if rows and misses >= 2:
                break
            continue
        if not (STRING_WINDOW[0] <= desc_va < STRING_WINDOW[1]):
            misses += 1
            if rows and misses >= 2:
                break
            continue
        misses = 0
        kanji = elf_string(raw, kanji_va) or ''
        rows.append({
            'index': i,
            'name': name,
            'kanji': kanji,
            'text': desc,
            'name_va': f'0x{name_va:08X}',
            'kanji_va': f'0x{kanji_va:08X}' if kanji else None,
            'desc_va': f'0x{desc_va:08X}',
            'extra': f'0x{extra:08X}',
            'kind': 'spirit' if len(kanji) == 1 else 'ability',
        })
    return rows


def build_payload(path: Path, raw: bytes, rows: list[dict]) -> dict:
    return {
        'source': path.name,
        'source_bytes': len(raw),
        'table_va': f'0x{TABLE_VA:08X}',
        'stride': STRIDE,
        'rows': rows,
        'counts': {
            'rows': len(rows),
            'spirit': sum(r['kind'] == 'spirit' for r in rows),
            'ability': sum(r['kind'] == 'ability' for r in rows),
        },
    }


def self_test() -> int:
    """Synthetic executable: two-row table, one command and one ability."""
    size = 0x400000
    raw = bytearray(size)
    block = 0x335E50 - VBASE + FOFF
    strings = [(0x335E50, '熱血'), (0x335E60, '熱'),
               (0x335E70, '１ターンの間、与えるダメージが２倍になる。'),
               (0x335EC0, '援護攻撃'), (0x335EE0, '援護攻撃を行う。')]
    for va, text in strings:
        off = va - VBASE + FOFF
        enc = text.encode('cp932') + b'\x00'
        raw[off:off + len(enc)] = enc
    assert block >= 0
    base = TABLE_VA - VBASE + FOFF
    struct.pack_into('<4I', raw, base, 0x335E50, 0x335E60, 0x335E70, 0)
    struct.pack_into('<4I', raw, base + STRIDE, 0x335EC0, 0, 0x335EE0, 0)
    rows = read_table(bytes(raw))
    assert len(rows) == 2, rows
    assert rows[0]['kind'] == 'spirit' and rows[0]['kanji'] == '熱', rows[0]
    assert rows[1]['kind'] == 'ability' and rows[1]['kanji'] == '', rows[1]
    assert rows[0]['name'] == '熱血' and '２倍' in rows[0]['text']
    print('self-test OK: 2 rows (1 spirit command, 1 ability)')
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('slps', nargs='?', type=Path, help='SLPS_258.87')
    ap.add_argument('--out', type=Path, default=OUT_DEFAULT)
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.slps:
        ap.error('give the path to SLPS_258.87 (a cold ISO is not enough)')
    raw = args.slps.read_bytes()
    if len(raw) < 0x3FA290 - VBASE + FOFF + STRIDE:
        print(f'{args.slps}: too small ({len(raw)} B) - not the boot ELF?',
              file=sys.stderr)
        return 2

    rows = read_table(raw)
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
        print(f'  {r["index"]:2d} {mark} {r["name"]:<12} {r["text"][:40]}')
    print('\nNext: python3 tools/add_spirits_to_package.py '
          f'--json {args.out} --write')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
