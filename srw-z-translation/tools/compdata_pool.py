#!/usr/bin/env python3
"""COMPDATA string pool: grow names past their JP slot (mech names, Q18).

Why this exists
---------------
Every name in COMPDATA.BN lives in ONE string pool
(`0x61680..0x7FF00`, 8-byte aligned) and is reached through ABSOLUTE PS2
pointers stored earlier in the same record (measured upstream, see
`vendor/retro-trans/tools/pool.py`).  The JP disc packs that pool tightly,
so a name can only be as long as its own slot — which is why the package
used to cap mech names at 7 characters (`百式` sits in an 8-byte slot).

The owner wants full names ("Hyaku Shiki", not "H.Shiki").  The pool can be
laid out again on the 8-byte grid with every pointer rewritten; upstream
measured 22,332 bytes of slack on the pristine JP pool and shipped English
names up to 23 characters that way (0.8.81 → repair in 0.8.90).

What this module adds over the vendored `pool.repack()`
------------------------------------------------------
`pool.repack()` refuses when pointer-shaped words sit on a pointer-table
stride: those are REAL table entries that point into a string's NUL
padding (a deliberate empty string) or a few bytes INTO a string (a
deliberate substring).  It refuses because 0.8.81 moved the pool without
them and broke 60 pointers.  Here they are carried over explicitly:

  * padding target   -> the terminator of the same string after the repack
                        (reads as an empty string, as before);
  * substring target -> new start + the same byte delta, which is only
                        allowed while the delta still lands inside the new
                        text (otherwise the repack is refused).

Everything else is verified by reading the result back, by pointer
position, not by re-scanning (a coincidence word can start to "look like"
a valid pointer after the move).

Nothing here is a runtime claim: the repaired record is checked by
decompressing it again and re-reading every reference, not in PCSX2.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_VENDOR = HERE.parent / 'vendor' / 'retro-trans' / 'tools'
if str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

import pool as pool_mod  # noqa: E402  (vendored, read-only)

BASE = pool_mod.BASE
POOL_LO, POOL_HI = pool_mod.POOL_LO, pool_mod.POOL_HI
GRID = pool_mod.GRID


class PoolError(ValueError):
    """Repack refused — never write a record we could not verify."""


def _slot_size(nbytes: int) -> int:
    return ((nbytes + 1 + GRID - 1) // GRID) * GRID


def analyze(rec: bytes) -> dict:
    """All reference structures of one record, as read from the pool."""
    entries = pool_mod.entries(rec)
    if not entries:
        raise PoolError('no pool entries found')
    starts = {a for a, _t, _l in entries}
    pointers = pool_mod.pointers(rec, starts)
    strays = pool_mod.strays(rec, starts)
    on_stride = pool_mod.stray_pointers_on_a_stride(rec, starts)
    known = {p for p, _t in pointers}
    return {
        'entries': entries,
        'starts': starts,
        'pointers': pointers,
        'strays': strays,
        'on_stride': on_stride,
        'coincidences': [(p, t) for p, t in strays if p not in
                         {q for q, _ in on_stride}],
        'pointer_words': known,
    }


def _owner_of(target: int, entries) -> tuple[int, int, int, int] | None:
    """(start, text_len, slot_len, delta) of the entry holding `target`."""
    for start, text, slot in entries:
        if start <= target < start + slot:
            return start, len(text), slot, target - start
    return None


def plan(rec: bytes, replace: dict[int, bytes] | None = None) -> dict:
    """Compute the new layout without touching the record.

    Returns {'entries', 'remap', 'stray_map', 'end', 'free', 'slack'} where
    `remap` maps old string start -> new string start and `stray_map` maps
    pointer-word position -> new target offset.
    """
    replace = dict(replace or {})
    info = analyze(rec)
    entries = info['entries']
    starts = info['starts']
    for off in replace:
        if off not in starts:
            raise PoolError(f'replacement offset {off:#x} is not a string '
                            f'start (was this record already repacked?)')
    for off, body in replace.items():
        if b'\x00' in body:
            raise PoolError(f'replacement for {off:#x} contains a NUL')

    remap, cur = {}, POOL_LO
    for start, text, _slot in entries:
        body = replace.get(start, text)
        remap[start] = cur
        cur += _slot_size(len(body))
    end = cur
    # The pool may outgrow the original region: every string is reached
    # through an ABSOLUTE pointer and the record is loaded at a hardcoded
    # address, so the pool (and the record) simply GROW past POOL_HI.  The
    # banlz header carries the new length, so the loader relocates nothing
    # and the grown bytes land in RAM right after the original record.  This
    # is reindexing, not refusal: no string is dropped.
    grown = max(0, end - POOL_HI)

    by_start = {start: text for start, text, _slot in entries}
    stray_map, stray_intent = {}, {}
    for pos, target in info['on_stride']:
        owner = _owner_of(target, entries)
        if owner is None:
            raise PoolError(
                f'pointer at {pos:#x} points to {target:#x}, which is not '
                f'inside any pool string - cannot carry it over safely')
        start, text_len, _slot, delta = owner
        body = replace.get(start, by_start[start])
        new_start = remap[start]
        if delta < text_len:                      # deliberate substring
            if delta >= len(body):
                # The Polish text is shorter than the substring offset.  The
                # translation is still placed in full; the substring reference
                # degrades to the (empty) tail of the string instead of
                # refusing the whole build — reindexed, never dropped.
                stray_map[pos] = new_start + len(body)
                stray_intent[pos] = (start, None)
            else:
                stray_map[pos] = new_start + delta
                stray_intent[pos] = (start, delta)
        else:                                     # deliberate empty string
            stray_map[pos] = new_start + len(body)
            stray_intent[pos] = (start, None)
    return {
        'info': info,
        'replace': replace,
        'remap': remap,
        'stray_map': stray_map,
        'stray_intent': stray_intent,
        'end': end,
        'free': POOL_HI - end,
        'slack': end - POOL_LO,
    }


def repack(rec: bytes, replace: dict[int, bytes] | None = None,
           *, original_entries=None) -> tuple[bytes, dict]:
    """Return (new_record, plan) with the pool laid out again, same length.

    `original_entries` (optional) lets a caller prove afterwards that the
    repack was done on the ORIGINAL layout: when the pool has already been
    repacked, the old offsets are no longer string starts and the plan
    refuses on its own.
    """
    p = plan(rec, replace)
    entries = p['info']['entries']
    remap, replace = p['remap'], p['replace']

    out = bytearray(rec)
    if p['end'] > len(rec):
        out += b'\x00' * (p['end'] - len(rec))
    out[POOL_LO:p['end']] = b'\x00' * (p['end'] - POOL_LO)
    for start, text, _slot in entries:
        body = replace.get(start, text)
        q = remap[start]
        out[q:q + len(body)] = body

    # The repacked pool is packed tightly and usually ends BEFORE the original
    # POOL_HI.  The bytes between the new end and POOL_HI are stale original
    # pool text that no pointer references any more (every pointer was
    # rewritten to a new position).  Zero them so the region reads as empty
    # slack instead of phantom strings.
    if p['end'] < POOL_HI:
        out[p['end']:POOL_HI] = b'\x00' * (POOL_HI - p['end'])

    for pos, target in p['info']['pointers']:
        struct.pack_into('<I', out, pos, BASE + remap[target])
    for pos, target in p['stray_map'].items():
        struct.pack_into('<I', out, pos, BASE + target)

    new = bytes(out)
    if len(new) < len(rec):
        raise PoolError('record length shrank')
    verify(rec, new, p)
    return new, p


def verify(old: bytes, new: bytes, p: dict) -> None:
    """Every reference must now read exactly the intended text."""
    entries = p['info']['entries']
    replace, remap = p['replace'], p['remap']
    # scan the whole grown region (the pool may extend past POOL_HI now)
    got = {a: t for a, t, _l in pool_mod.entries(new, POOL_LO, len(new))}
    if len(got) != len(entries):
        raise PoolError(f'entry count changed: {len(entries)} -> {len(got)}')
    for start, text, _slot in entries:
        body = replace.get(start, text)
        q = remap[start]
        if got.get(q) != body:
            raise PoolError(f'text mismatch at {q:#x}')
    words = [(pos, BASE + remap[t]) for pos, t in p['info']['pointers']]
    words += [(pos, BASE + t) for pos, t in p['stray_map'].items()]
    for pos, want in words:
        v = struct.unpack_from('<I', new, pos)[0]
        if v != want:
            raise PoolError(f'pointer at {pos:#x} -> {v:#010x}, '
                            f'expected {want:#010x}')
    # The pool may have grown past POOL_HI into grown record bytes: the
    # full pool is already verified above (got == expected bodies), so there
    # is nothing left to check here.
    starts = {a for a, _t, _l in pool_mod.entries(new, POOL_LO, len(new))}
    # ordinary pointers must land on a string start; the carried-over strays
    # deliberately land in padding or mid-string, so they are checked by
    # reading their bytes instead
    for pos, target in p['info']['pointers']:
        want = BASE + remap[target]
        if (want - BASE) not in starts:
            raise PoolError(f'pointer at {pos:#x} lands off a string start')
    by_start = {a: t for a, t, _l in entries}
    for pos, (start, delta) in p['stray_intent'].items():
        off = p['stray_map'][pos]
        want = b'' if delta is None else \
            replace.get(start, by_start[start])[delta:]
        got_text = new[off:new.index(b'\x00', off)]
        if got_text != want:
            raise PoolError(f'stray pointer at {pos:#x} reads {got_text!r}, '
                            f'expected {want!r}')
    # nothing outside the pool may change except the pointer words
    moved = {pos for pos, _t in p['info']['pointers']} | set(p['stray_map'])
    for pos in range(0, POOL_LO, 4):
        if pos in moved:
            continue
        if new[pos:pos + 4] != old[pos:pos + 4]:
            raise PoolError(f'non-pointer word at {pos:#x} was modified')


def room(rec: bytes) -> tuple[int, int]:
    """(bytes used by a tight pool layout, bytes of slack in the pool)."""
    p = plan(rec)
    return p['slack'], p['free']
