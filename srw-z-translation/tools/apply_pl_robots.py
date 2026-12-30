#!/usr/bin/env python3
"""Write Polish mech names into COMPDATA.BN (first view importer, Q18).

The translator's `03_roboty.md` names are the *display* names; the JP ones
sit in a NUL slot of the COMPDATA string pool, 7 characters wide for some
mechs (`百式`).  Q15 asked for longer names and the owner wants full ones
("Hyaku Shiki", not "H.Shiki"), so the pool is laid out again with every
pointer rewritten — see `tools/compdata_pool.py` and `docs/LIMITY_Z.md` §24.

Name matching
-------------
`03_roboty.md` names come straight from the mech table (`w[0]` pool
pointer of every 68-byte mech record), so a filled `PL:` is applied to the
exact pool string the record points at.  The same Japanese name can be
shared by several records; it is one string, so it is written once.

Encoding (hypothesis, see §24)
------------------------------
COMPDATA strings are drawn by the menu reader (`0x13A290`), where byte
values `0x2E..0x3D` are CONTROL CODES.  So:

  * ASCII letters/punctuation outside that range stay 1 byte;
  * `.`/digits inside it use the private half-width atlas codes from
    `pl_font_codes.json` (`0x8540..`), exactly like upstream's `menuhw`;
  * Polish letters use their private atlas code (2 bytes) as well —
    NOT the reserved dialogue bytes (`@`, `#`, `<`, …), because `<` and `=`
    are control codes here and the dialogue mapping is the script path;
  * `:`/`;`/`<`/`=` have no atlas glyph and fall back to fullwidth.

Whether the patched font really draws those private codes through the menu
reader is a HYPOTHESIS until the owner's PCSX2 check; the tool therefore
prints what it wrote and refuses anything it cannot encode.

Usage
-----
    python3 tools/apply_pl_robots.py --check                 # dry run
    python3 tools/apply_pl_robots.py --write --out local/out/compdata.bn
    python3 tools/apply_pl_robots.py --md <returned 03_roboty.md>

Default input is the ignored `local/inputs/data/compdata.bn`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / 'vendor' / 'retro-trans' / 'tools'))

import banlz                    # noqa: E402
import compdata_pool as cpool   # noqa: E402
import apply_pl_translation as apt  # noqa: E402

DEFAULT_COMPDATA = PROJECT / 'local' / 'inputs' / 'data' / 'compdata.bn'
DEFAULT_MD = PROJECT / 'local' / 'work' / 'widoki' / '03_roboty.md'

# The COMPDATA.BN extent on the disc: 74 sectors (upstream apply_pool.py).
SEC = 2048
EXTENT_SECTORS = 74

_FONT = json.loads((HERE / 'pl_font_codes.json').read_text(encoding='utf-8'))
_PRIVATE = {g['char']: g['code'] for g in _FONT['glyphs']}
CONTROL_LO, CONTROL_HI = 0x2E, 0x3D


import re as _re

# Fullwidth forms and CJK punctuation the game font draws directly
# (the JP pool text itself carries them, e.g. '％', '＜', '－'); they
# are encodable as cp932 two-byte sequences and are NOT menu control
# codes, so Polish text may keep them verbatim.
_EXTRA_OK = _re.compile(r'[\uFF00-\uFF65\u3001-\u303F\u30FB\u2018-\u201F\u2014\u2015\u2025-\u2027\u00B7]')


def encode_menu(text: str) -> bytes:
    """Encode one Polish string for the COMPDATA menu reader.

    Raises ValueError for anything the font cannot draw (kana, kanji,
    characters outside the atlas that are not plain ASCII).
    """
    out = bytearray()
    for ch in text:
        o = ord(ch)
        if CONTROL_LO <= o <= CONTROL_HI:
            if ch in _PRIVATE:
                code = _PRIVATE[ch]
                out += bytes([code >> 8, code & 0xFF])
            else:
                # no half-width cell (':', ';', '<', '='): the fullwidth
                # form is a normal glyph, not a control code
                out += chr(0xFF00 + o - 0x20).encode('cp932')
        elif ch in _PRIVATE and o > 0x7F:
            code = _PRIVATE[ch]
            out += bytes([code >> 8, code & 0xFF])
        elif o < 0x80:
            out.append(o)
        elif _EXTRA_OK.match(ch):
            # fullwidth punctuation/symbols the game font draws as-is
            out += ch.encode('cp932')
        else:
            raise ValueError(f'{ch!r} is not drawable by the Polish font '
                             f'(kana/kanji must be translated, not copied)')
    return bytes(out)


def load_record(path: Path) -> bytes:
    items = list(banlz.decompress_all(path.read_bytes()))
    if not items:
        raise SystemExit(f'no banlz record in {path}')
    return bytes(items[0][1])


def mech_name_offsets(path: Path) -> dict[str, int]:
    """JP mech name -> pool offset of the string its record points at."""
    import compdata_index as cdi
    cd = cdi.extract_all(str(path))
    out = {}
    for m in cd['mechs']:
        name = m.get('name')
        if not name:
            continue
        out.setdefault(name, m['name_ptr'] - cpool.BASE)
    return out


def collect_pl(md_path: Path) -> dict[str, str]:
    """Filled `PL:` robot names, keyed by the JP name from the element."""
    entries = apt.parse_md_pl(md_path.read_text(encoding='utf-8'))
    out = {}
    for e in entries:
        if not e['pl']:
            continue
        jp = e['jp_body'].strip()
        if '\n' in jp:
            continue
        out[jp] = e['pl'].strip()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--compdata', type=Path, default=DEFAULT_COMPDATA)
    ap.add_argument('--md', type=Path, default=DEFAULT_MD)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--allow-shrink', action='store_true',
                    help='also rewrite names whose Polish text is shorter')
    args = ap.parse_args()

    if not args.compdata.exists():
        raise SystemExit(f'missing {args.compdata} (ignored local/ input)')
    rec = load_record(args.compdata)
    slack, free = cpool.room(rec)
    print(f'record {len(rec)} B, pool slack {slack} B, free {free} B')

    offsets = mech_name_offsets(args.compdata)
    pl = collect_pl(args.md) if args.md.exists() else {}
    if not pl:
        print(f'no filled PL: names in {args.md} - nothing to write')
        return 0

    replace, skipped = {}, []
    for jp, text in sorted(pl.items()):
        off = offsets.get(jp)
        if off is None:
            skipped.append((jp, 'name not in the mech table'))
            continue
        try:
            body = encode_menu(text)
        except ValueError as exc:
            skipped.append((jp, str(exc)))
            continue
        old = dict((a, t) for a, t, _l in
                   cpool.pool_mod.entries(rec))[off]
        if len(body) <= len(old) and not args.allow_shrink:
            continue      # fits the shipped slot: no repack needed
        replace[off] = body

    print(f'{len(pl)} filled names, {len(replace)} need the pool repacked, '
          f'{len(skipped)} skipped')
    for jp, why in skipped[:20]:
        print(f'  skip {jp}: {why}')

    if not replace:
        return 0
    new, plan = cpool.repack(rec, replace)
    grown = sum(len(b) - len(dict((a, t) for a, t, _l in
                                  plan['info']['entries'])[off])
                for off, b in replace.items())
    print(f'repack OK: +{grown} B of text, pool ends {plan["end"]:#x}, '
          f'{plan["free"]} B left')

    blob = banlz.compress_record(new)
    limit = EXTENT_SECTORS * SEC
    print(f'fast coder: {len(blob)} B (extent {limit} B)')
    if len(blob) > limit:
        print('does not fit - running the optimal parser (slow)')
        blob = banlz.compress_record_optimal(new)
        print(f'optimal coder: {len(blob)} B')
    if len(blob) > limit:
        raise SystemExit(f'REFUSED: recompressed {len(blob)} > extent {limit}')

    # readback: decompress what we are about to write and check every name
    chk = list(banlz.decompress_all(blob))
    if not chk:
        raise SystemExit('readback failed: no banlz record in the output')
    if bytes(chk[0][1]) != new:
        raise SystemExit('readback failed: record differs after recompress')
    print(f'readback OK ({len(new)} B record)')

    if not args.write:
        print('\n(dry run - pass --write to emit the patched file)')
        return 0
    out = args.out or (PROJECT / 'local' / 'out' / 'compdata.bn')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    print(f'wrote {out} ({len(blob)} B)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
