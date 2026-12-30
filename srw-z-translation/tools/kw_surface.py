#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KW surface — write Polish encyclopedia terms & sources (MtVZknKW.bin).

MtVZknKW.BIN is a banlz archive of 52 ``KYWD`` records (the encyclopedia
keyword/term entries).  The record layout is the same as the CHAR records
in MtVZknPt.bin (see :mod:`zkn_surface`): a 32-byte binary header + an
XOR-0x5E-obfuscated payload that decodes to ``ZKAN`` + kind + version +
a chunk stream:

    DSIZ (u32 scalar)  DATA (u32 scalar)  WORD SRCE DSCR DSC2

``WORD`` carries the term (``[Termin]``) and ``SRCE`` the source series
(``[Źródło]``).  Both are plain CP932 fields with their own u32 length —
there are no pointers into them, so they may be grown freely: the record
is rebuilt, ``DSIZ``/``DATA`` recomputed from the chunk-stream end, and
recompressed.  Polish full spelling is written in full (no byte limit at
write time; the MD ``limit:`` is a display budget only).

Sources:
* ``WORD``  — from ``07_przedmioty.md`` (49 of the 52 KW terms are
  entries there) and/or ``09_encyklopedia.md`` ``[Termin]``.
* ``SRCE``  — from ``09_encyklopedia.md`` ``[Źródło]`` (not present in
  any earlier MD; 14 sources).

Names are menu-encoded (:func:`apply_pl_robots.encode_menu`).  JP text is
matched with whitespace normalization.  A JP that maps to several PL
texts is assigned to records in order.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import banlz  # noqa: E402
import zkn  # noqa: E402

from apply_pl_robots import encode_menu  # noqa: E402
from zkn_surface import (  # noqa: E402
    REC_HEADER, SZ_OFF, _norm, _decode, _parse_chunks, _build_payload)

# per-JP duplicate cursor so identical JP text maps to distinct records in
# order (distinct terms may share a JP name across the MD files)
_word_cursor: dict[str, int] = {}
_srce_cursor: dict[str, int] = {}


def _rebuild_record(rec: bytes, word_idx: dict, srce_idx: dict,
                    skip_acc: list) -> tuple[bytes, dict]:
    """Rebuild one KYWD record with Polish WORD/SRCE."""
    size = struct.unpack_from('<I', rec, SZ_OFF)[0]
    payload = rec[REC_HEADER:REC_HEADER + size]
    plain = zkn.deobf(payload)
    header, data_chunks, tail = _parse_chunks(plain)

    info = {'word': 0, 'srce': 0}
    new_chunks: list[tuple[str, bytes]] = []
    for tag, data in data_chunks:
        if tag in ('WORD', 'SRCE'):
            jp = _norm(_decode(data))
            idx = word_idx if tag == 'WORD' else srce_idx
            cursor = _word_cursor if tag == 'WORD' else _srce_cursor
            pls = idx.get(jp)
            if not pls:
                new_chunks.append((tag, data))
                continue
            k = cursor.get(jp, 0)
            if k >= len(pls):
                k = len(pls) - 1  # more records than PL values: reuse last
            pl = pls[k]
            cursor[jp] = k + 1
            try:
                new_chunks.append((tag, encode_menu(pl)))
                info['word' if tag == 'WORD' else 'srce'] += 1
            except ValueError as exc:
                skip_acc.append((jp, tag, f'niekodowalne menu: {exc}'))
                new_chunks.append((tag, data))
        else:
            new_chunks.append((tag, data))

    new_plain = _build_payload(header, new_chunks, tail)
    new_payload = zkn.obf(new_plain)
    new_rec = bytearray(rec[:REC_HEADER])
    new_rec[SZ_OFF:SZ_OFF + 4] = len(new_payload).to_bytes(4, 'little')
    new_rec[SZ_OFF + 4:SZ_OFF + 8] = len(new_payload).to_bytes(4, 'big')
    new_rec += new_payload
    return bytes(new_rec), info


def apply_kw(kw_blob: bytes, word_entries, srce_entries, log=print):
    """Patch a KW (MtVZknKW.bin) blob in memory.

    ``word_entries`` / ``srce_entries`` are lists of
    ``(jp_text, pl_text, source)``.  Returns ``(new_blob, info)``;
    ``new_blob`` is None when nothing changed.
    """
    def _index(entries):
        idx: dict[str, list[str]] = {}
        for jp, pl, _src in entries:
            idx.setdefault(_norm(jp), []).append(pl)
        return idx

    word_idx = _index(word_entries)
    srce_idx = _index(srce_entries)
    _word_cursor.clear()
    _srce_cursor.clear()

    items = list(banlz.decompress_all(kw_blob))
    recs = []
    for _hdr, data in items:
        if data is None:
            raise SystemExit('KW: corrupt banlz record in archive')
        recs.append(bytes(data))

    total_word = total_srce = 0
    all_skip: list[tuple] = []
    changed = False
    new_recs = []
    for rec in recs:
        new_rec, info = _rebuild_record(rec, word_idx, srce_idx, all_skip)
        total_word += info['word']
        total_srce += info['srce']
        if info['word'] or info['srce']:
            changed = True
        new_recs.append(new_rec)

    if not changed:
        log(f'KW: nothing to change ({len(word_entries)} word, '
            f'{len(srce_entries)} srce checked)')
        return None, {'applied': 0, 'word': 0, 'srce': 0, 'skipped': all_skip}

    out = bytearray()
    for rec in new_recs:
        out += banlz.compress_record(rec)

    # readback
    chk = list(banlz.decompress_all(bytes(out)))
    if len(chk) != len(new_recs):
        raise SystemExit(f'KW readback failed: {len(chk)} != {len(new_recs)} records')
    for i, (_hdr, data) in enumerate(chk):
        if bytes(data) != new_recs[i]:
            raise SystemExit(f'KW readback failed at record {i}')
    log(f'KW: {total_word} WORD + {total_srce} SRCE name(s) written, '
        f'{len(recs)} records, readback OK')
    info = {'applied': total_word + total_srce, 'word': total_word,
            'srce': total_srce, 'skipped': all_skip, 'new_size': len(out)}
    return bytes(out), info


def parse_encyklopedia_md(md_text: str):
    """Parse 09_encyklopedia.md into (word_entries, srce_entries).

    ``[Termin]`` -> WORD, ``[Źródło]`` -> SRCE.  Each entry is
    ``(jp, pl, source)`` for filled PL fields.
    """
    word, srce = [], []
    cur = None
    for line in md_text.splitlines():
        m = re.match(r'^(\d+)\. \[(Termin|Źródło)\]', line)
        if m:
            cur = {'kind': m.group(2)}
            continue
        m = re.match(r'^   JP: (.+)$', line)
        if m and cur is not None:
            cur['jp'] = m.group(1)
            continue
        m = re.match(r'^   PL: (.*)$', line)
        if m and cur is not None:
            pl = m.group(1).strip()
            if pl:
                if cur['kind'] == 'Termin':
                    word.append((cur['jp'].strip(), pl, '09_encyklopedia.md'))
                else:
                    srce.append((cur['jp'].strip(), pl, '09_encyklopedia.md'))
            cur = None
    return word, srce


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--kw', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'MtVZknKW.bin')
    ap.add_argument('--md09', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '09_encyklopedia.md')
    ap.add_argument('--md07', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '07_przedmioty.md')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()

    # WORD: 09 [Termin] first, then 07 entries that match KW WORD JP
    word_entries, srce_entries = [], []
    if args.md09.exists():
        word_entries, srce_entries = parse_encyklopedia_md(
            args.md09.read_text(encoding='utf-8'))
    # supplement WORD from 07 (entries whose JP is a KW WORD)
    if args.md07.exists():
        import apply_pl_translation as apt
        known_words = {jp for jp, _pl, _s in word_entries}
        for e in apt.parse_md_pl(args.md07.read_text(encoding='utf-8')):
            if e.get('pl') and e['jp_body'].strip() not in known_words:
                word_entries.append((e['jp_body'].strip(), e['pl'].strip(),
                                     '07_przedmioty.md'))
    print(f'{len(word_entries)} word, {len(srce_entries)} srce entries')
    new, info = apply_kw(args.kw.read_bytes(), word_entries, srce_entries)
    for jp, tag, why in info['skipped'][:20]:
        print(f'  skip [{tag}] {jp[:40]!r}: {why}')
    if new is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new)
        print(f'wrote {args.out} ({len(new)} B)')
