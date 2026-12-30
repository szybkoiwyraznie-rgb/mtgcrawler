#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZKN surface — write Polish encyclopedia character names (MtVZknPt.bin).

MtVZknPt.BIN is a banlz archive of 411 ``CHAR`` records (the encyclopedia
character entries).  Each record decompresses to a 32-byte binary header
followed by a payload; the payload is XOR-0x5E obfuscated and decodes to
``ZKAN`` + kind + version + a chunk stream:

    DSIZ (u32 scalar)  DATA (u32 scalar)  CHFN CHNN PRDC ACTR VOIC LOOK
    DSCR DSC2 ...

``CHFN`` carries the character's full name and ``CHNN`` the alias; both
are plain CP932 fields with their own u32 length, so they may be grown
freely — there are no pointers into them.  The two scalar fields ``DSIZ``
and ``DATA`` are derived from the chunk-stream end (``DSIZ = end - 24``,
``DATA = end - 32``, the fixed offsets of the DSIZ/DATA entries) and are
refreshed when the stream is rebuilt.

The translation source is ``00_postacie.md``: ``[Postać]`` entries map to
``CHFN``, ``[Alias]`` entries to ``CHNN``.  The JP field in the game is
exactly as long as the JP name (6 B / 4 B), but Polish full spelling has
no byte limit — the record is rebuilt and recompressed, so longer Polish
names are written in full (the "przepakować w encyklopedii" note in the
MD header).  Names are menu-encoded (:func:`apply_pl_robots.encode_menu`).

JP text is matched with whitespace normalization.  A JP that maps to
several different PL texts (the MD warns aliases of different people may
share JP text) is assigned to records in order; a conflict is reported.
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

REC_HEADER = 32
SZ_OFF = 0x0C  # u32 payload size (LE and BE at 0x0C/0x10)
_WS = re.compile(r'[\s　]+')

# CHNN (alias) assignments already made, keyed by (CHFN, CHNN) JP pair.
# The same character may appear in two records with the same alias JP —
# that is one person, so the PL is reused.  Distinct characters that
# share an alias JP (the MD warns this happens) each consume their own
# PL field in record order.
_chnn_assigned: dict[tuple[str, str], str] = {}
_chnn_cursor: dict[str, int] = {}


def _norm(text: str) -> str:
    return _WS.sub('', text)


def _decode(b: bytes) -> str:
    try:
        return b.decode('cp932').rstrip('\x00')
    except UnicodeDecodeError:
        return b.decode('cp932', errors='replace').rstrip('\x00')


def _parse_chunks(plain: bytes):
    """Parse a deobfuscated payload into ordered chunk parts.

    ``plain`` must already be deobfuscated (this function does NOT call
    :func:`zkn.deobf` — :func:`zkn.parse` would deobfuscate again).
    Returns ``(header, data_chunks, tail)`` where ``header`` is the
    16-byte ZKAN header, ``data_chunks`` is a list of ``(tag, bytes)``
    in stream order (DSIZ/DATA scalars are dropped — they are recomputed),
    and ``tail`` is the zero padding after the last chunk.
    """
    # replicate zkn.parse's chunk walk without re-obfuscating
    magic, kind = plain[0:4], plain[4:8]
    data_chunks: list[tuple[str, bytes]] = []
    last_end = 16
    i = 16
    n = len(plain)
    while i + 8 <= n:
        tag = plain[i:i + 4]
        if not all(0x20 <= c < 0x7F for c in tag):
            break
        val = struct.unpack_from('<I', plain, i + 4)[0]
        name = tag.decode('latin1')
        if name in ('DSIZ', 'DATA'):
            last_end = i + 8
            i += 8
            continue
        if i + 8 + val > n:
            break
        data_chunks.append((name, bytes(plain[i + 8:i + 8 + val])))
        last_end = i + 8 + val
        i += 8 + val
    tail = bytes(plain[last_end:])
    header = bytes(plain[:16])
    return header, data_chunks, tail


def _build_payload(header: bytes, data_chunks, tail: bytes) -> bytes:
    """Rebuild a deobfuscated payload from chunk parts.

    DSIZ/DATA are emitted first (fixed offsets 16 and 24) and their
    values recomputed from the new chunk-stream end.
    """
    out = bytearray(header)
    for tag in ('DSIZ', 'DATA'):
        out += tag.encode('latin1')
        out += b'\x00\x00\x00\x00'
    for tag, data in data_chunks:
        out += tag.encode('latin1')
        out += struct.pack('<I', len(data))
        out += data
    chunk_end = len(out)
    dsiz = chunk_end - 24
    data_v = chunk_end - 32
    out[20:24] = struct.pack('<I', dsiz)
    out[28:32] = struct.pack('<I', data_v)
    out += tail
    return bytes(out)


def _rebuild_record(rec: bytes, chfn_idx: dict, chnn_idx: dict,
                    prdc_idx: dict, skip_acc: list) -> tuple[bytes, dict]:
    """Rebuild one CHAR record with Polish CHFN/CHNN/PRDC.

    ``chfn_idx`` / ``chnn_idx`` / ``prdc_idx`` map normalized JP -> list of
    PL texts.  CHFN (character name): the same JP in several records is the
    same character, so its PL is reused for every record.  CHNN (alias):
    distinct PL values are consumed in record order; when they run out the
    record is left JP and reported.  PRDC (series name): the same JP series
    in several records reuses the single PL (a series name is a dictionary
    spelling, identical PL by contract).
    """
    size = struct.unpack_from('<I', rec, SZ_OFF)[0]
    payload = rec[REC_HEADER:REC_HEADER + size]
    plain = zkn.deobf(payload)
    header, data_chunks, tail = _parse_chunks(plain)

    info = {'chfn': 0, 'chnn': 0, 'prdc': 0}
    new_chunks: list[tuple[str, bytes]] = []
    chfn_jp = chnn_jp = None
    for tag, data in data_chunks:
        if tag == 'CHFN':
            chfn_jp = _norm(_decode(data))
        elif tag == 'CHNN':
            chnn_jp = _norm(_decode(data))
        if tag in ('CHFN', 'CHNN', 'PRDC'):
            jp = _norm(_decode(data))
            idx = {'CHFN': chfn_idx, 'CHNN': chnn_idx, 'PRDC': prdc_idx}[tag]
            pls = idx.get(jp)
            if not pls:
                new_chunks.append((tag, data))
                continue
            if tag == 'CHFN':
                # same JP = same character; reuse the single PL
                pl = pls[0]
                try:
                    new_chunks.append((tag, encode_menu(pl)))
                    info['chfn'] += 1
                except ValueError as exc:
                    skip_acc.append((jp, tag, f'niekodowalne menu: {exc}'))
                    new_chunks.append((tag, data))
            elif tag == 'PRDC':
                # series name: dictionary spelling, single PL reused
                pl = pls[0]
                try:
                    new_chunks.append((tag, encode_menu(pl)))
                    info['prdc'] += 1
                except ValueError as exc:
                    skip_acc.append((jp, tag, f'niekodowalne menu: {exc}'))
                    new_chunks.append((tag, data))
            else:
                # alias: key by (CHFN, CHNN).  Same person in two records
                # reuses the PL; distinct people sharing an alias JP each
                # consume their own PL field in record order.
                key = (chfn_jp or '', jp)
                if key in _chnn_assigned:
                    pl = _chnn_assigned[key]
                else:
                    k = _chnn_cursor.get(jp, 0)
                    if k >= len(pls):
                        skip_acc.append((jp, tag,
                                         f'brak PL dla aliasu (rekord {k+1}/{len(pls)})'))
                        new_chunks.append((tag, data))
                        continue
                    pl = pls[k]
                    _chnn_cursor[jp] = k + 1
                    _chnn_assigned[key] = pl
                try:
                    new_chunks.append((tag, encode_menu(pl)))
                    info['chnn'] += 1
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


def apply_zkn(zkn_blob: bytes, postac_entries, alias_entries,
              series_entries=None, log=print):
    """Patch a ZKN (MtVZknPt.bin) blob in memory.

    ``postac_entries`` / ``alias_entries`` are lists of
    ``(jp_text, pl_text, source)`` for the CHFN / CHNN chunks.
    ``series_entries`` (optional) is the same shape for the PRDC chunk —
    the series name of each character record.  Returns ``(new_blob, info)``;
    ``new_blob`` is None when nothing changed.
    """
    series_entries = series_entries or []

    def _index(entries):
        idx: dict[str, list[str]] = {}
        for jp, pl, _src in entries:
            idx.setdefault(_norm(jp), []).append(pl)
        return idx

    chfn_idx = _index(postac_entries)
    chnn_idx = _index(alias_entries)
    prdc_idx = _index(series_entries)
    _chnn_cursor.clear()
    _chnn_assigned.clear()

    items = list(banlz.decompress_all(zkn_blob))
    recs = []
    for _hdr, data in items:
        if data is None:
            raise SystemExit('ZKN: corrupt banlz record in archive')
        recs.append(bytes(data))

    total_chfn = total_chnn = total_prdc = 0
    all_skip: list[tuple] = []
    changed = False
    new_recs = []
    for rec in recs:
        new_rec, info = _rebuild_record(
            rec, chfn_idx, chnn_idx, prdc_idx, all_skip)
        total_chfn += info['chfn']
        total_chnn += info['chnn']
        total_prdc += info['prdc']
        if info['chfn'] or info['chnn'] or info['prdc']:
            changed = True
        new_recs.append(new_rec)

    if not changed:
        log(f'ZKN: nothing to change ({len(postac_entries)} postać, '
            f'{len(alias_entries)} alias, {len(series_entries)} series '
            f'checked)')
        return None, {'applied': 0, 'chfn': 0, 'chnn': 0, 'prdc': 0,
                      'skipped': all_skip}

    # rebuild the archive: recompress every record (greedy; the member is
    # replaced wholesale by patch_iso, so records need not fit their
    # original compressed span)
    out = bytearray()
    for rec in new_recs:
        out += banlz.compress_record(rec)

    # readback
    chk = list(banlz.decompress_all(bytes(out)))
    if len(chk) != len(new_recs):
        raise SystemExit(f'ZKN readback failed: {len(chk)} != {len(new_recs)} records')
    for i, (_hdr, data) in enumerate(chk):
        if bytes(data) != new_recs[i]:
            raise SystemExit(f'ZKN readback failed at record {i}')
    log(f'ZKN: {total_chfn} CHFN + {total_chnn} CHNN + {total_prdc} PRDC '
        f'name(s) written, {len(recs)} records, readback OK')
    info = {'applied': total_chfn + total_chnn + total_prdc,
            'chfn': total_chfn, 'chnn': total_chnn, 'prdc': total_prdc,
            'skipped': all_skip, 'new_size': len(out)}
    return bytes(out), info


def parse_postacie_md(md_text: str):
    """Parse 00_postacie.md into (postac_entries, alias_entries).

    Each entry is ``(jp, pl, source)`` for filled PL fields.
    """
    postac, alias = [], []
    cur = None
    for line in md_text.splitlines():
        m = re.match(r'^(\d+)\. \[(Postać|Alias)\]', line)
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
                if cur['kind'] == 'Postać':
                    postac.append((cur['jp'].strip(), pl, '00_postacie.md'))
                else:
                    alias.append((cur['jp'].strip(), pl, '00_postacie.md'))
            cur = None
    return postac, alias


def parse_roboty_md(md_text: str):
    """Parse 03_roboty.md into (series_entries, robot_entries).

    ``[Seria]`` entries carry the series name — they live in the ZKN
    PRDC chunk, so they are returned as ``series_entries``.
    ``[Robot]`` entries carry the robot (mecha) name — they live in the
    COMPDATA pool, so they are returned as ``robot_entries``.  Each entry
    is ``(jp, pl, source)`` for filled PL fields.
    """
    series, robots = [], []
    cur = None
    for line in md_text.splitlines():
        m = re.match(r'^(\d+)\. \[(Seria|Robot)\]', line)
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
                if cur['kind'] == 'Seria':
                    series.append((cur['jp'].strip(), pl, '03_roboty.md'))
                else:
                    robots.append((cur['jp'].strip(), pl, '03_roboty.md'))
            cur = None
    return series, robots


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--zkn', type=Path,
                    default=HERE / 'local' / 'inputs' / 'data' / 'MtVZknPt.bin')
    ap.add_argument('--md', type=Path,
                    default=HERE / 'translations' / 'pl1' / 'PL' / 'widoki'
                    / '00_postacie.md')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()

    postac, alias = parse_postacie_md(args.md.read_text(encoding='utf-8'))
    print(f'{len(postac)} postać, {len(alias)} alias entries')
    new, info = apply_zkn(args.zkn.read_bytes(), postac, alias)
    for jp, tag, why in info['skipped'][:20]:
        print(f'  skip [{tag}] {jp[:40]!r}: {why}')
    if new is not None and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(new)
        print(f'wrote {args.out} ({len(new)} B)')
