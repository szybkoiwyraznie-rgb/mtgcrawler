#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""COMPDATA.BN surface — write all Polish pool text in one repack.

COMPDATA.BN is one banlz record (524,032 B) at hardcoded RAM
``0x006D6800`` with a string pool (``0x61680..0x7FF00``, ~3,435 entries,
8-byte aligned) referenced by absolute RAM pointers.  Fields that grow
are handled by repacking the whole pool and rewriting every pointer
(tools/compdata_pool.py); the record keeps its exact length.

This module imports every translation view whose text lives in the
COMPDATA pool:

* ``03_roboty.md``   — mech names and series names;
* ``04_bronie.md``   — weapon names (short/long, shared pool strings);
* ``05_umiejetnosci.md`` — ability names and help-panel descriptions;
* ``07_przedmioty.md``   — item/part names and descriptions;
* ``08_interfejs.md``    — UI/stat strings that live in the pool.

Matching handles two shapes:

* **whole-string** — the element's JP text is exactly a pool string
  (names, single-line fields);
* **line-wise** — the element's JP text is one line of a multi-line
  pool string (help panels; the translator package splits them line by
  line).  The pool string is rebuilt with the matching lines replaced,
  the other lines kept verbatim.

Whitespace variants are tolerated: the JP pool text uses ideographic
spaces and bare spacing, the translator MD may differ.  A JP line that
occurs in several pool strings is written to all of them (identical JP
line, identical PL by contract).

The patched member is recompressed with the fast greedy banlz encoder:
the ISO member is replaced wholesale by :func:`iso_pack.patch_iso`, so
the compressed size does not need to fit the original extent span.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import banlz                # noqa: E402
import compdata_pool as cpool  # noqa: E402
import apply_pl_translation as apt  # noqa: E402
from apply_pl_robots import encode_menu, load_record  # noqa: E402

_WS = re.compile(r'[\s　]+')


def _norm(text: str) -> str:
    """Collapse all whitespace variants (JP pool text uses ideographic
    spaces and bare spacing; translator MD may differ)."""
    return _WS.sub('', text)


def collect_entries(md_paths):
    """Filled ``PL:`` entries from the given MD files.

    Returns ``[(jp_text, pl_text, source_file)]`` in file/element order.
    """
    out = []
    for md in md_paths:
        if not md.exists():
            continue
        for e in apt.parse_md_pl(md.read_text(encoding='utf-8')):
            jp = (e.get('jp_body') or '').strip()
            pl = (e.get('pl') or '').strip()
            if jp and pl:
                out.append((jp, pl, md.name))
    return out


def collect_pool_quotes(md_path: Path):
    """Filled ``PL:`` entries from 02_cytaty_bitewne.md that carry NO
    ``blok:`` line — the COMPDATA pool battle quotes."""
    import srvc_surface
    entries = srvc_surface.parse_quote_entries_raw(md_path)
    return [(jp, pl, md_path.name) for jp, pl, blok, src in entries
            if not blok]


def load_record_bytes(blob: bytes) -> bytes:
    items = list(banlz.decompress_all(blob))
    if not items:
        raise SystemExit('COMPDATA: no banlz record in the input')
    return bytes(items[0][1])


def _apply_to_pool_string(raw: bytes, pl_lines: dict[int, str]) -> bytes:
    """Rebuild one pool string (CP932 bytes) with the given lines replaced.

    ``pl_lines`` maps line index -> Polish replacement (str).  Each PL
    line is menu-encoded to bytes (the pool string is a menu string, so
    Polish letters use the private atlas codes, not raw CP932).  Lines not
    listed stay verbatim.  Returns the rebuilt CP932 byte string.
    """
    lines = raw.split(b'\n')
    out = []
    for i, line in enumerate(lines):
        if i in pl_lines:
            out.append(encode_menu(pl_lines[i]))
        else:
            out.append(line)
    return b'\n'.join(out)


def apply_compdata(compdata_blob: bytes, entries, log=print):
    """Patch the COMPDATA record in memory.

    ``entries`` is a list of ``(jp_text, pl_text, source)``.
    Returns ``(new_blob, info)`` where ``info`` counts applied/skipped/
    refused and lists skip reasons; ``new_blob`` is None when nothing
    changed.
    """
    rec = load_record_bytes(compdata_blob)
    pool_entries = cpool.pool_mod.entries(rec)
    by_off = {off: text for off, text, _slot in pool_entries}

    # whole-string index: normalized JP text -> offsets
    by_text: dict[str, list[int]] = {}
    for off, text, _slot in pool_entries:
        try:
            key = text.decode('cp932')
        except UnicodeDecodeError:
            continue
        by_text.setdefault(_norm(key), []).append(off)

    # line index: (normalized line) -> list of (offset, line_idx)
    by_line: dict[str, list[tuple[int, int]]] = {}
    for off, text, _slot in pool_entries:
        try:
            key = text.decode('cp932')
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(key.split('\n')):
            by_line.setdefault(_norm(line), []).append((off, i))

    replace: dict[int, bytes] = {}
    # per-offset line replacements {off: {line_idx: pl_line}}
    line_repl: dict[int, dict[int, str]] = {}
    # offsets claimed by a WHOLE-string replacement (multi- or single-line)
    claimed: set[int] = set()
    applied = 0
    skipped: list[tuple] = []

    # TWO PASSES.  A multi-line JP is matched FIRST as a whole pool string
    # (the collapsed text is the identity — the MD may break lines where the
    # pool string does not).  If no whole string matches, it is matched
    # line-wise and claims every pool string it fills.  A single-line JP is
    # a whole pool string (written directly) or a line of one or more pool
    # strings.  A single-line entry writes its PL to every pool string that
    # contains the line AND is NOT already claimed — a full string translation
    # overrides a fragment.  A fragment whose every target is claimed is
    # subsumed (no write, no error: the full translation already covers it).
    # A genuine conflict (same line, different PL in an unclaimed string) is
    # a parser error.
    multi = [(jp, pl, src) for jp, pl, src in entries if '\n' in jp]
    single = [(jp, pl, src) for jp, pl, src in entries if '\n' not in jp]

    # --- Pass 1: multi-line entries --------------------------------------
    for jp, pl, src in multi:
        # 1a. whole-string match: the collapsed JP equals one pool string
        offsets = by_text.get(_norm(jp))
        if offsets:
            try:
                body = encode_menu(pl)
            except ValueError as exc:
                skipped.append((jp, src, f'niekodowalne menu: {exc}'))
                continue
            for off in offsets:
                if off in claimed:  # already claimed by an earlier entry
                    continue
                if off not in replace:
                    replace[off] = body
                    claimed.add(off)
                    applied += 1
            continue
        # 1b. line-wise match: the JP is a run of lines inside pool strings
        jp_lines = jp.split('\n')
        cand_offs = None
        missing = False
        for jline in jp_lines:
            n = _norm(jline)
            if n not in by_line:
                skipped.append((jp, src, f'linia {jline[:20]!r} nie w poolu'))
                missing = True
                break
            found = {off for off, _ in by_line[n]}
            cand_offs = found if cand_offs is None else (cand_offs & found)
        if missing or not cand_offs:
            continue
        for off in cand_offs:
            lr = line_repl.setdefault(off, {})
            lines = by_off[off].decode('cp932').split('\n')
            pos = 0
            ok = True
            for jline in jp_lines:
                while pos < len(lines) and _norm(lines[pos]) != _norm(jline):
                    pos += 1
                if pos >= len(lines):
                    ok = False
                    break
                if pos in lr and lr[pos] != pl:
                    skipped.append((jp, src,
                                    f'konflikt: linia {pos} wpisu '
                                    f'{off:#x} nadpisana'))
                    ok = False
                    break
                lr[pos] = pl
                pos += 1
            if ok:
                claimed.add(off)
                applied += 1

    # --- Pass 2: single-line entries -------------------------------------
    for jp, pl, src in single:
        # whole-string match: the pool string is exactly this JP
        offsets = by_text.get(_norm(jp))
        if offsets:
            try:
                body = encode_menu(pl)
            except ValueError as exc:
                skipped.append((jp, src, f'niekodowalne menu: {exc}'))
                continue
            for off in offsets:
                if off in line_repl or off in claimed:
                    # claimed by a multi-line entry (full-string overrides)
                    continue
                if off not in replace:
                    replace[off] = body
                    claimed.add(off)
                    applied += 1
            continue
        # not a whole string: a line of one or more multi-line pool strings
        targets = by_line.get(_norm(jp))
        if not targets:
            skipped.append((jp, src, 'tekst JP nie w poolu COMPDATA'))
            continue
        try:
            encode_menu(pl)  # validate encodability
        except ValueError as exc:
            skipped.append((jp, src, f'niekodowalne menu: {exc}'))
            continue
        # skip pool strings already claimed by a multi-line entry (the
        # full-string translation overrides this fragment)
        unclaimed = [(off, i) for off, i in targets
                     if off not in line_repl and off not in claimed]
        if not unclaimed:
            continue  # fully subsumed by multi-line translations
        for off, i in unclaimed:
            lr = line_repl.setdefault(off, {})
            if i in lr and lr[i] != pl:
                skipped.append((jp, src,
                                f'konflikt: linia {i} wpisu {off:#x} '
                                f'została już przepisana na inny PL'))
                continue
            lr[i] = pl
            applied += 1

    # rebuild every touched pool string
    for off, lr in line_repl.items():
        try:
            body = _apply_to_pool_string(by_off[off], lr)
        except ValueError as exc:
            # A PL line that cannot be menu-encoded is a build error, not a
            # refusal — it is raised hard below.
            skipped.append((by_off[off][:40].decode('cp932', errors='replace'),
                            'line-wise', f'niekodowalne menu: {exc}'))
            continue
        replace[off] = body

    # No silent refusal: a JP not in the pool, an unencodeable PL, or a
    # conflict is a parser error (the JP text in the MD comes from the
    # game, so it must be present; routing already sends each entry to the
    # surface that holds its JP).  Anything left here is a genuine
    # mismatch — raise hard, never drop.
    if skipped:
        for jp, src, why in skipped[:20]:
            log(f'  ERROR [{src}] {jp[:40]!r}: {why}')
        raise SystemExit(f'COMPDATA: {len(skipped)} parser error(s) — '
                         f'żadna linijka nie została odrzucona, '
                         f'budowa zatrzymana')

    if not replace:
        log(f'COMPDATA: nothing to change ({len(entries)} entries checked)')
        return None, {'applied': 0, 'skipped': []}

    new_rec, plan = cpool.repack(rec, replace)
    grown = sum(len(b) - len(by_off[off])
                for off, b in replace.items())
    # The pool may have outgrown the original region: the record is grown
    # past POOL_HI (grown record bytes stay zero, the banlz header carries
    # the new length).  Reindexed, nothing refused.
    grow = max(0, plan['end'] - cpool.POOL_HI)
    if grow:
        log(f'COMPDATA: pool grew {grow} B past the original region; '
            f'record grown to {len(new_rec)} B (reindexed, 0 refusals)')
    log(f'COMPDATA: {applied} pool string(s) written (+{grown} B), '
        f'pool ends {plan["end"]:#x}, {plan["free"]} B free')

    blob = banlz.compress_record(new_rec)
    # readback: decompress what we will write and compare to the record
    chk = list(banlz.decompress_all(blob))
    if not chk or bytes(chk[0][1]) != new_rec:
        raise SystemExit('COMPDATA readback failed after recompress')
    log(f'COMPDATA: recompressed {len(compdata_blob)} -> {len(blob)} B '
        f'(greedy), readback OK')
    info = {'applied': applied, 'skipped': [],
            'grown': grown, 'free': plan['free'],
            'new_size': len(blob)}
    return blob, info


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--compdata', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'compdata.bn')
    ap.add_argument('--md-dir', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()

    files = [args.md_dir / n for n in
             ('03_roboty.md', '04_bronie.md', '05_umiejetnosci.md',
              '07_przedmioty.md', '08_interfejs.md')]
    entries = collect_entries(files)
    print(f'{len(entries)} filled PL entries from COMPDATA-bound views')
    blob = args.compdata.read_bytes()
    new, info = apply_compdata(blob, entries)
    for jp, src, why in info['skipped'][:20]:
        print(f'  skip [{src}] {jp[:40]!r}: {why}')
    if new is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new)
        print(f'wrote {args.out} ({len(new)} B)')
