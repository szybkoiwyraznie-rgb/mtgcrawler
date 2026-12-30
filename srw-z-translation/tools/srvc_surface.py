#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SRVC surface — write Polish battle quotes into BTL/SRVC.BIN.

BTL/SRVC.BIN is an uncompressed, .SEG-indexed quote file: SEG is a u32
array of block offsets (EOF sentinel last); each block carries a
grouping table, an (id, offset) index and a NUL-terminated CP932 string
pool.  The vendor ``srvc.py`` parses and rebuilds it (``srvc.parse`` /
``srvc.build``), recomputing every index offset.

INVARIANT (upstream, see vendor ``srvc_apply.py``): SRVC is
byte-budgeted for scripted attack sequences fetched BY BYTE OFFSET from
the index tables.  One over-long string slides every offset after it in
its block — but ``srvc.build`` RECOMPUTES every ``(id, offset)`` index
offset and the whole SEG array, and the ISO member is replaced
wholesale by :func:`iso_pack.patch_iso`.  A Polish quote that is longer
than its Japanese source is therefore RELOCATED: it is written at a new
pool offset and every index that pointed at the old offset is repointed
to the new one.  Shorter text is front-padded with spaces to the exact
JP byte length (padding at the front gives the animation box filler to
consume before it reaches the words, and N Japanese bytes = N columns,
so the width is unchanged).  Longer text is never refused.

A JP quote that is not found in SRVC.BIN, or a PL quote that cannot be
menu-encoded, is a PARSER ERROR (the JP text in the MD comes from the
game, so it must be present; an unencodeable PL is a build error) — it
is raised hard, never silently dropped.

Only strings that look like quotes (carry 「) are touched; every other
string, including binary records that merely decode as kanji, is copied
through byte for byte.  Since the ISO member is replaced wholesale by
:func:`iso_pack.patch_iso`, the file may shrink or grow freely.

This module imports the ``02_cytaty_bitewne.md`` entries that carry a
``blok:`` metadata line (the SRVC quotes); entries without ``blok:``
are COMPDATA pool quotes and belong to :mod:`compdata_surface`.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import srvc  # noqa: E402

from apply_pl_robots import encode_menu  # noqa: E402

_WS = re.compile(r'[\s　]+')


def _norm(text: str) -> str:
    return _WS.sub('', text)


def parse_quote_entries(md_path: Path):
    """Parse 02_cytaty_bitewne.md, capturing ``blok:`` metadata.

    Returns ``[(jp_text, pl_text, block, source)]`` for every filled
    entry.  ``block`` is a list of integers from the ``blok:`` line, or
    None for pool quotes (no ``blok:`` line).
    """
    entries = []
    lines = md_path.read_text(encoding='utf-8').split('\n')
    current = None

    # Metadata prefixes that are NOT part of the JP/PL text.  Every one of
    # them terminates the field it precedes; none may leak into jp_body.
    _META = ('limit:', 'tokeny:', 'EN:', 'blok:', 'bloki:', 'seria:',
             'postać:', 'właściciel:', 'mechy:', 'część:', 'umiejętność:',
             'źródło:', 'nazwa spirita:', 'mówi:')

    def finish():
        nonlocal current
        if current is not None and current.get('jp') and current.get('pl'):
            entries.append((current['jp'], current['pl'],
                            current.get('blok'), md_path.name))
        current = None


    for line in lines:
        m = re.match(r'^(\d+)\. \[(.+?)\]', line)
        if m:
            finish()
            current = {'jp': [], 'pl': [], 'blok': None}
            continue
        if current is None:
            continue
        stripped = line.strip()
        if stripped.startswith('blok:') or stripped.startswith('bloki:'):
            current['blok'] = [int(x) for x in re.split(r'[、,]',
                                                         stripped.split(':', 1)[1])
                               if x.strip().isdigit()]
            continue
        if stripped.startswith('JP:'):
            current['jp'].append(stripped[3:].strip())
            continue
        if stripped.startswith('PL:'):
            current['pl'].append(stripped[3:].strip())
            continue
        # every other metadata line is context, never JP/PL content
        if any(stripped.startswith(p) for p in _META):
            continue
        if line.startswith('   '):
            content = line[3:].strip()
            if current['jp'] and not current['pl']:
                current['jp'].append(content)
            elif current['pl']:
                current['pl'].append(content)
            continue
        if not stripped:
            finish()
            continue
    finish()
    return [('\n'.join(jp).strip(), '\n'.join(pl).strip(), b, src)
            for jp, pl, b, src in entries]


def parse_quote_entries_raw(md_path: Path):
    """Same as :func:`parse_quote_entries` (all filled entries, pool
    quotes included).  Used by the COMPDATA pool-quote routing."""
    return parse_quote_entries(md_path)


def _is_quote(s: str) -> bool:
    return '「' in s


def apply_srvc(srvc_blob: bytes, seg_blob: bytes, entries, log=print):
    """Patch SRVC.BIN in memory.

    ``entries`` is a list of ``(jp_text, pl_text, block, source)``
    (only the ones carrying a ``blok:`` number; pool quotes with
    ``block=None`` are skipped — they belong to the COMPDATA surface).
    Returns ``(new_srvc_blob, new_seg_blob, info)``; both blobs are None
    when nothing changed.
    """
    entries = [(jp, pl, b, src) for jp, pl, b, src in entries if b]
    seg = srvc.read_seg(seg_blob)
    blocks = srvc.parse(srvc_blob, seg)

    # map normalized JP quote -> [(block_idx, string_idx)]
    by_quote: dict[str, list[tuple[int, int]]] = {}
    for bi, b in enumerate(blocks):
        for si, s in enumerate(b.strings):
            try:
                txt = s.decode('cp932')
            except UnicodeDecodeError:
                continue
            if _is_quote(txt):
                by_quote.setdefault(_norm(txt), []).append((bi, si))

    replace: dict[tuple[int, int], bytes] = {}
    applied = 0
    errors: list[tuple] = []
    for jp, pl, block, src in entries:
        key = _norm(jp)
        targets = by_quote.get(key)
        if not targets:
            # Brak JP w grze to BŁĄD parsera, nie odrzucenie: tekst JP w MD
            # pochodzi z gry, więc jest tam z wymogu. Nieznalezienie = parser
            # nie zlokalizował źródła — zbłąd, który uniemożliwia dalsze
            # budowanie planu. Zgłaszamy go jako twardy błąd.
            errors.append((jp, src, 'cytat JP nie znaleziony w SRVC.BIN'))
            continue
        # restrict to the named block(s) when the MD gives them
        if block is not None:
            allowed = set(block)
            targets = [t for t in targets if t[0] in allowed]
            if not targets:
                errors.append((jp, src,
                               f'blok {block}: cytat JP nie znaleziony'))
                continue
        try:
            body = encode_menu(pl)
        except ValueError as exc:
            # PL z nieoryginalnym znakiem to błąd builda/tłumaczenia, nie
            # odrzucenie — zgłaszamy jako twardy błąd.
            errors.append((jp, src, f'niekodowalne menu: {exc}'))
            continue
        for bi, si in targets:
            old = blocks[bi].strings[si]
            if len(body) < len(old):
                # pad at the FRONT to the exact JP byte length
                body = b' ' * (len(old) - len(body)) + body
            # LONGER text is RELOCATED, never refused: srvc.build recomputes
            # every (id, offset) index offset and the whole SEG array, and the
            # ISO member is replaced wholesale by iso_pack.patch_iso, so a
            # grown string simply moves to a new pool offset and every index
            # that pointed at the old offset is repointed.  No byte-budget
            # refusal is possible here.
            if bytes(body) == bytes(old):
                continue
            replace[(bi, si)] = bytes(body)
            applied += 1

    # Brak JP / nieodkodowalne PL to błędy parsera: nie odrzucamy, lecz
    # twardo zgłaszamy — budowa planu nie może kontynuować się z linijką,
    # której źródło nie zostało zlokalizowane lub która nie może zostać
    # zakodowana. Żadna linijka tłumaczenia nie zostaje odrzucona.
    if errors:
        for jp, src, why in errors[:20]:
            log(f'  ERROR [{src}] {jp[:40]!r}: {why}')
        raise SystemExit(f'SRVC: {len(errors)} parser error(s) — '
                         f'brak JP w grze lub nieodkodowalny PL; '
                         f'żadna linijka nie została odrzucona, budowa '
                         f'zatrzymana')

    if not replace:
        log(f'SRVC: nothing to change ({len(entries)} entries checked)')
        return None, None, {'applied': 0, 'skipped': []}

    for (bi, si), body in replace.items():
        blocks[bi].strings[si] = body
    new_bin, new_seg = srvc.build(blocks)

    # readback: re-parse and confirm the changed strings
    chk_blocks = srvc.parse(new_bin, srvc.read_seg(new_seg))
    for (bi, si), body in replace.items():
        got = chk_blocks[bi].strings[si]
        if bytes(got) != bytes(body):
            raise SystemExit(f'SRVC readback failed at block {bi} str {si}')
    log(f'SRVC: {applied} quote(s) written (in-place/relocated), '
        f'{len(srvc_blob)} -> {len(new_bin)} B, readback OK')
    info = {'applied': applied, 'skipped': [],
            'new_size': len(new_bin)}
    return new_bin, new_seg, info


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--srvc', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'srvc.bin')
    ap.add_argument('--seg', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'srvc.seg')
    ap.add_argument('--md', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '02_cytaty_bitewne.md')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    entries = parse_quote_entries(args.md)
    print(f'{len(entries)} SRVC quote entries (with blok:)')
    new_bin, new_seg, info = apply_srvc(
        args.srvc.read_bytes(), args.seg.read_bytes(), entries)
    for jp, src, why in info.get('skipped', [])[:20]:
        print(f'  skip [{src}] {jp[:40]!r}: {why}')
    if new_bin is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new_bin)
        args.out.with_suffix('.seg').write_bytes(new_seg)
        print(f'wrote {args.out} ({len(new_bin)} B)')
