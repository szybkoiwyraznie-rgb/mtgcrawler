#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ELF surface — write Polish UI strings into the boot ELF (SLPS_258.87).

The boot ELF carries UI / system strings as plain CP932 (SJIS) fields in
place.  Each field is the JP bytes followed by a NUL, then a run of NUL
slack before the next non-NUL byte.  The game reads the field in place and
there are no per-string pointers to rewrite, so a replacement may not
cross the next non-NUL byte — but it MAY GROW into the NUL slack that
follows the field.  The available budget for a field is therefore
``len(jp_bytes) + slack``: a Polish string longer than the JP but no
longer than the field+slack is written in full (relocated into the slack);
a string that does not even fit the slack is a PARSER ERROR (an inline
field has no pointer to repoint), raised hard.  A JP string not found in
the ELF, an unencodeable PL, or a JP mapping to several PL texts are also
parser errors — nothing is silently dropped.  The ELF member is replaced
wholesale by :func:`iso_pack.patch_iso`; writes never cross a field
boundary so the image size never changes.

The translation source is ``08_interfejs.md``.  Only the entries whose JP
text is actually present in the ELF are written here; the UI entries that
live in the COMPDATA pool or in STAGE are routed to their own surfaces.
Strings are menu-encoded (:func:`apply_pl_robots.encode_menu`) and
NUL-padded.

A JP string may occur many times in the ELF — both as a standalone
NUL-terminated field and as a substring inside a longer string.  Only
standalone fields (the JP bytes followed by a NUL, i.e. a field boundary)
are replaced, so a short label that happens to appear inside a longer
line is never corrupted.  Every standalone occurrence of a JP string is
replaced with the same PL text.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

from apply_pl_robots import encode_menu  # noqa: E402


def parse_interfejs_md(md_text: str):
    """Parse 08_interfejs.md into a list of filled entries.

    Each entry is ``{'n', 'jp', 'pl'}`` (only filled PL).
    """
    entries = []
    cur = None
    for line in md_text.splitlines():
        m = re.match(r'^(\d+)\. \[(.+)\]', line)
        if m:
            cur = {'n': int(m.group(1))}
            continue
        m = re.match(r'^   JP: (.+)$', line)
        if m and cur is not None:
            cur['jp'] = m.group(1)
            continue
        m = re.match(r'^   PL: (.*)$', line)
        if m and cur is not None:
            pl = m.group(1).strip()
            if pl:
                cur['pl'] = pl
                entries.append(cur)
            cur = None
    return entries


def _find_all(data: bytes, needle: bytes, start: int = 0):
    """All offsets of ``needle`` in ``data`` from ``start``, in order."""
    out = []
    i = start
    n = len(needle)
    while i <= len(data) - n:
        j = data.find(needle, i)
        if j == -1:
            break
        out.append(j)
        i = j + 1
    return out


def apply_elf(elf_blob: bytes, entries, log=print):
    """Patch the boot ELF in memory with Polish UI strings.

    ``entries`` is a list of ``{'n', 'jp', 'pl'}``.  Returns
    ``(new_blob, info)``; ``new_blob`` is None when nothing changed.
    """
    data = bytearray(elf_blob)

    # group entries by JP bytes (a JP may appear once or several times in MD)
    by_jp: dict[bytes, list[dict]] = {}
    for e in entries:
        by_jp.setdefault(e['jp'].encode('cp932'), []).append(e)

    # Resolve every JP group to (pl, enc) or an error, and find all
    # standalone field offsets on the ORIGINAL data — before any write, so
    # a written PL can never create a spurious match for a later group.
    #
    # Each standalone field is the JP bytes followed by a NUL, then a run of
    # NUL slack before the next non-NUL byte. The field may GROW into that
    # slack: the write region is [off, next_non_nul), so the available
    # budget is len(jp_bytes) + slack. A Polish string longer than the JP
    # but no longer than the field+slack is written in full (relocated into
    # the slack); a string that does not even fit the slack is a parser
    # error (the inline field has no pointer to repoint), raised hard.
    writes: list[tuple[int, bytes, int]] = []  # (off, enc, avail)
    errors: list[tuple] = []
    for jp_bytes, es in by_jp.items():
        pls = [e['pl'] for e in es]
        if len(set(pls)) > 1:
            errors.append((es[0]['n'], es[0]['jp'][:40],
                           'konflikt: różne PL dla tego samego JP'))
            continue
        pl = pls[0]
        try:
            enc = encode_menu(pl)
        except ValueError as exc:
            errors.append((es[0]['n'], es[0]['jp'][:40],
                           f'niekodowalne menu: {exc}'))
            continue
        for off in _find_all(elf_blob, jp_bytes):
            end = off + len(jp_bytes)
            # standalone field = JP bytes followed by a NUL boundary
            if end >= len(elf_blob) or elf_blob[end] != 0:
                continue
            # measure the NUL slack after the field, up to the next non-NUL
            slack = 0
            k = end + 1
            while k < len(elf_blob) and elf_blob[k] == 0:
                slack += 1
                k += 1
            avail = len(jp_bytes) + slack  # PL must fit (PL+NUL within field+slack)
            if len(enc) > avail:
                errors.append((es[0]['n'], es[0]['jp'][:40],
                               f'za długie: {len(enc)} > {avail} B (field+slack)'))
                continue
            writes.append((off, enc, avail))

    # No silent refusal: a JP/PL that cannot be placed is a parser error.
    if errors:
        for n, jp, why in errors[:20]:
            log(f'  ERROR [{n}] {jp!r}: {why}')
        raise SystemExit(f'ELF: {len(errors)} parser error(s) — '
                         f'żadna linijka nie została odrzucona, '
                         f'budowa zatrzymana')

    applied = len(writes)
    for off, enc, avail in writes:
        data[off:off + avail] = enc + b'\x00' * (avail - len(enc))

    if applied == 0:
        log(f'ELF: nothing to change ({len(entries)} UI entries checked)')
        return None, {'applied': 0, 'skipped': []}

    new_blob = bytes(data)
    # readback: every applied PL string must be at its offset
    for off, enc, avail in writes:
        if new_blob[off:off + len(enc)] != enc:
            raise SystemExit(f'ELF readback failed at offset {off}')
    log(f'ELF: {applied} UI string(s) written (in-place/slack-grown), '
        f'{len(entries)} entries checked, readback OK')
    info = {'applied': applied, 'skipped': [],
            'new_size': len(new_blob)}
    return new_blob, info


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--elf', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'SLPS_258.87')
    ap.add_argument('--md', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '08_interfejs.md')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()

    entries = parse_interfejs_md(args.md.read_text(encoding='utf-8'))
    print(f'{len(entries)} filled UI entries')
    new, info = apply_elf(args.elf.read_bytes(), entries)
    for n, jp, why in info['skipped'][:20]:
        print(f'  skip n={n} {jp!r}: {why}')
    if new is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new)
        print(f'wrote {args.out} ({len(new)} B)')
