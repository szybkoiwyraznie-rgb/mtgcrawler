# -*- coding: utf-8 -*-
"""SRW Z COMPDATA.BN index extractor — the REAL index structures.

COMPDATA.BN decompresses (banlz) to one big record. Within that record:

  WEAPON RECORDS (region starts ~0x328c4)
    Each record = 36 bytes (9 u32 words):
      w[0] = w[1] = pointer to weapon name in string pool
      w[2]..w[7] = stats (damage, range, EN cost, etc.)
      w[8] = flags
    Detection: w[0] == w[1] and w[0] is a valid pool pointer.
    Stride between records = 36 bytes. Gaps > 36 mark new weapon lists.

  MECH RECORDS (region starts 0x4cae4)
    Each record = 68 bytes (17 u32 words):
      w[0]  = pointer to mech name in string pool
      w[1]  = byte offset from WEAPON_BASE to this config's weapon list
      w[2]..w[16] = stats, flags, config data
    WEAPON_BASE = 0x31410 (so w[1] + WEAPON_BASE = absolute record offset
    of the first weapon in this config's list).

  STRING POOL (0x61680–0x7FF00, 3,435 entries, 8-byte aligned)
    All names, descriptions, UI text live here. Pointers are absolute
    virtual addresses (BASE = 0x006D6800).

  DISPLAY-NAME LISTS (vendor patch_compdata.py regions):
    WPN_LO..WPN_HI = 0x66380..0x6C000  (weapon + ability names)
    UNIT_LO..UNIT_HI = 0x6C000..0x72000 (mech + ability names)
    TITLE_LO..TITLE_HI = 0x72000..0x74000 (episode/term titles)

  ENCYCLOPEDIA (separate files MtVZkn*.bin, not in compdata.bn):
    MtVZknRt.bin = ROBO entries (mechs) — PRDC chunk = series/franchise
    MtVZknPt.bin = CHAR entries (characters)
    MtVZknKW.bin = KYWD entries (keywords)

This module extracts all index structures and builds the linkage:
  mech -> [weapon names] via w[1] offset
  mech -> series via encyclopedia PRDC chunk
  character -> series via encyclopedia PRDC chunk
"""

import struct
import collections
import os
import sys

# Add vendor path for banlz/pool
_VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       '..', 'vendor', 'retro-trans', 'tools')
sys.path.insert(0, os.path.normpath(_VENDOR))

import banlz
import pool as pool_mod

# ZKN cipher: XOR 0x5E but skip 0x00 and 0x5E themselves (involution map)
_ZKN_MAP = bytes(c if c in (0x00, 0x5E) else c ^ 0x5E for c in range(256))


def _zkn_deobf(b):
    return bytes(b).translate(_ZKN_MAP)


# ── Constants ──────────────────────────────────────────────────────────────
WEAPON_BASE = 0x31410       # w[1] in mech record + WEAPON_BASE = weapon list offset
MECH_REC_START = 0x4cae4    # first mech record
MECH_REC_STRIDE = 68        # bytes per mech record (17 u32 words)
WEAPON_REC_STRIDE = 36      # bytes per weapon record (9 u32 words)

WPN_LO, WPN_HI = 0x66380, 0x6C000
UNIT_LO, UNIT_HI = 0x6C000, 0x72000
TITLE_LO, TITLE_HI = 0x72000, 0x74000


def load_compdata(path):
    """Decompress COMPDATA.BN and return (rec_bytes, entries, start_to_idx)."""
    with open(path, 'rb') as f:
        raw = f.read()
    items = list(banlz.decompress_all(raw))
    rec = bytes(items[0][1])
    entries = list(pool_mod.entries(rec))
    start_to_idx = {s: i for i, (s, _, _) in enumerate(entries)}
    return rec, entries, start_to_idx


def make_resolver(entries, start_to_idx):
    """Return a function that resolves a pool pointer to its string."""
    def resolve(v):
        if pool_mod.BASE <= v < pool_mod.BASE + pool_mod.REC_LEN:
            t = v - pool_mod.BASE
            idx = start_to_idx.get(t, -1)
            if idx >= 0:
                return entries[idx][1].decode('cp932', errors='replace')
        return None
    return resolve


def extract_weapon_records(rec, resolve):
    """Extract all weapon records from the record.

    Returns a list of dicts: {pos, name, words}

    The weapon region is one dense array of 36-byte records on a single
    stride grid (found by taking the longest run of stride-36 positions
    whose first word resolves to a short pool string, starting at or
    after WEAPON_BASE). 2963 records on the vanilla disc. The old
    scan-until-gap approach drifted in phase and picked up records from
    neighbouring structures, so it is gone.

    Note: per-mech weapon LISTS cannot be recovered from the mech
    records' w[1] field — the same w[1] values recur for unrelated
    mechs (e.g. 0x1838 for Mazinger Z, G-Falcon, Dautress Neo...), so
    w[1] is not a per-mech list pointer. See link_mech_weapons.
    """
    def _slot_name(pos):
        if pos < 0 or pos + WEAPON_REC_STRIDE > len(rec):
            return None
        name = resolve(struct.unpack_from('<I', rec, pos)[0])
        if name and len(name) < 50 and '\n' not in name and name != 'ダミー':
            return name
        return None

    best = None  # (length, start)
    for phase in range(WEAPON_REC_STRIDE):
        start = WEAPON_BASE + ((phase - WEAPON_BASE) % WEAPON_REC_STRIDE)
        pos = start
        length = 0
        run_start = None
        while pos + WEAPON_REC_STRIDE <= len(rec):
            if _slot_name(pos) is not None:
                if run_start is None:
                    run_start = pos
                length += 1
                if best is None or length > best[0]:
                    best = (length, run_start)
            else:
                run_start = None
                length = 0
            pos += WEAPON_REC_STRIDE
    if best is None:
        return []
    _, grid_start = best
    weapons = []
    pos = grid_start
    while True:
        name = _slot_name(pos)
        if name is None:
            break
        words = [struct.unpack_from('<I', rec, pos + i * 4)[0]
                 for i in range(9)]
        weapons.append({'pos': pos, 'name': name, 'words': words})
        pos += WEAPON_REC_STRIDE
    return weapons


def extract_mech_records(rec, resolve, weapons=None):
    """Extract all mech records from the record.

    Returns a list of dicts: {pos, name, name_ptr, words, weapon_offset}
    where weapon_offset = w[1] (byte offset from WEAPON_BASE to weapon list).

    If weapons is provided, only records whose weapon_offset points to an
    actual weapon record position are included (filters out UI strings at
    the tail of the region that happen to have pool-pointer names).
    """
    mechs = []
    pos = MECH_REC_START
    weapon_positions = set(w['pos'] for w in weapons) if weapons else None
    while pos + MECH_REC_STRIDE <= len(rec):
        v = struct.unpack_from('<I', rec, pos)[0]
        name = resolve(v)
        if name and len(name) < 40 and '\n' not in name:
            words = [struct.unpack_from('<I', rec, pos + i * 4)[0]
                     for i in range(17)]
            w1 = words[1]
            # Filter: weapon_offset must be non-zero, not 0xFFFF, and must
            # point to an actual weapon record (if weapons list is provided)
            if w1 == 0 or w1 == 0xFFFFFFFF:
                pos += MECH_REC_STRIDE
                continue
            if weapon_positions is not None:
                target = WEAPON_BASE + w1
                # Check if target is close to an actual weapon record position
                # (within 72 bytes — allows for header/padding before first weapon)
                found = any(abs(wp - target) < 72 for wp in weapon_positions)
                if not found:
                    pos += MECH_REC_STRIDE
                    continue
            mechs.append({
                'pos': pos,
                'name': name,
                'name_ptr': v,
                'words': words,
                'weapon_offset': w1,
            })
            pos += MECH_REC_STRIDE
        else:
            pos += 4
    return mechs


def link_mech_weapons(mechs, weapons):
    """Link each mech config to its weapon list.

    Returns a list of (mech, [weapon_names]) tuples.

    NO linkage is produced on purpose. The previous implementation
    assumed w[1] is a byte offset from WEAPON_BASE to the mech's weapon
    list and collected records until a >36-byte gap. Both halves are
    wrong on the vanilla disc (measured 2026-12-28):

    * Weapon lists are stored back-to-back in one dense stride-36
      array with no separator gaps, so "collect until gap" chains
      through neighbouring mechs' lists — that is how mechs ended up
      with ~130 weapons each in the translator package.
    * w[1] is not a per-mech list pointer: the same w[1] values recur
      for unrelated mechs (0x1838 for Mazinger Z, G-Falcon, Dautress
      Neo, Blaze Zaku Phantom...), and WEAPON_BASE + w[1] lands on a
      plausible record start for only ~7% of the 912 named stride
      records (60 records / 17 starts, mostly coincidental hits in a
      dense array). Signature checks fail (Great Mazinger's Scarlet
      Beam lands in Mazinger Z's supposed territory, ∀ Gundam's
      records point at the array start, Gunleon's at Mazinger
      weapons). The real mech->list linkage must live elsewhere in
      the game data (not in w[1]); deriving it needs game-code work,
      not more guessing at this field.

    Until that linkage is known, returning empty lists is the honest
    behaviour: the package omits per-mech weapon lists instead of
    fabricating them. The complete weapon array is still extracted
    (extract_weapon_records) and shown as the global weapon list.
    """
    return [(m, []) for m in mechs]


def group_mech_weapons(mech_weapons):
    """Group weapon lists by mech name (union across all configs).

    Returns an ordered dict: mech_name -> {configs: [...], weapons: [...]}
    where weapons is the union of all weapon lists across configs.
    """
    grouped = collections.OrderedDict()
    for m, weapons in mech_weapons:
        name = m['name']
        if name not in grouped:
            grouped[name] = {'configs': [], 'weapons': []}
        grouped[name]['configs'].append({
            'weapon_offset': m['weapon_offset'],
            'words': m['words'],
        })
        # Union weapons (dedupe, preserve order)
        for w in weapons:
            if w not in grouped[name]['weapons']:
                grouped[name]['weapons'].append(w)
    return grouped


def extract_scenario_chart(compdata_path):
    """Parse the scenario chart table (the game's own stage list).

    48-byte structs at record offset 0x5E150. Word 0 is a pool pointer
    to the episode title; byte 4 = chapter, byte 5 = episode number
    within the route segment (the two opening routes each restart at
    1, branch passes repeat episode numbers), byte 7 == 0x63 marks
    branch/route-select records stored after the main table, u16 at
    +28 = stage id (duplicated ids = variants of one stage). Entry n
    (0-based) corresponds to STAGE.BIN record n+1 — verified against
    the HSFC synopsis order and known anchors (record 1 = Setsuko
    ep.1, record 13 = Rand ep.1).

    Returns [{entry, title, chapter, episode, branch, stage_id, rec}].
    """
    rec, entries, start_to_idx = load_compdata(compdata_path)
    resolve = make_resolver(entries, start_to_idx)
    chart = []
    pos = 0x5E150
    while pos + 48 <= len(rec):
        title = resolve(struct.unpack_from('<I', rec, pos)[0])
        if not title:
            break
        b = rec[pos:pos + 48]
        chart.append({
            'entry': len(chart),
            'title': title,
            'chapter': b[4],
            'episode': b[5],
            'branch': b[7] == 0x63,
            'stage_id': struct.unpack_from('<H', b, 28)[0],
            'rec': len(chart) + 1,
        })
        pos += 48
    return chart


def extract_display_names(rec, lo, hi):
    """Extract NUL-delimited display names from a region."""
    names = []
    pos = lo
    while pos < hi:
        e = rec.find(b'\x00', pos)
        if e < 0 or e > hi:
            break
        text = rec[pos:e].decode('cp932', errors='replace')
        names.append(text)
        pos = e + 1
        while pos < hi and rec[pos] == 0:
            pos += 1
    return names


def extract_all(compdata_path):
    """Extract all index structures from COMPDATA.BN.

    Returns a dict with:
      weapons: list of weapon records
      mechs: list of mech records
      mech_weapons: list of (mech, [weapon_names])
      weapon_names: display names from WPN region
      unit_names: display names from UNIT region
      title_names: display names from TITLE region
    """
    rec, entries, start_to_idx = load_compdata(compdata_path)
    resolve = make_resolver(entries, start_to_idx)

    weapons = extract_weapon_records(rec, resolve)
    mechs = extract_mech_records(rec, resolve, weapons)
    mech_weapons = link_mech_weapons(mechs, weapons)

    weapon_display = extract_display_names(rec, WPN_LO, WPN_HI)
    unit_display = extract_display_names(rec, UNIT_LO, UNIT_HI)
    title_display = extract_display_names(rec, TITLE_LO, TITLE_HI)

    return {
        'weapons': weapons,
        'mechs': mechs,
        'mech_weapons': mech_weapons,
        'weapon_display': weapon_display,
        'unit_display': unit_display,
        'title_display': title_display,
    }


# ── Encyclopedia (MtVZkn*.bin) ──────────────────────────────────────────────

def load_zkn(path):
    """Load and decode a MtVZkn*.bin encyclopedia file using vendor zkn.py format.

    Format: banlz archive, one record per entry.
    record = 32-byte header [1][0x20 dataoff][0][size][size][0,0,0] + payload
    payload = deobf (XOR 0x5E, skip 0x00 and 0x5E)
    decoded = 'ZKAN' + kind + u32 version + chunk stream
    chunk = TAG(4) + u32 length + data

    Returns a list of entry dicts: {kind, chunks: [(tag, offset, data)]}
    """
    with open(path, 'rb') as f:
        raw = f.read()

    recs = banlz.decompress_all(bytearray(raw))
    entries = []
    for ri in range(len(recs)):
        dd, _ = banlz.decompress_record(raw, recs[ri][0])
        rec = bytes(dd)
        size = struct.unpack_from('<I', rec, 0x0C)[0]
        payload = rec[0x20:0x20 + size]
        p = _zkn_deobf(payload)

        # Parse header
        if len(p) < 16:
            continue
        magic = p[0:4].decode('latin1', errors='replace')
        kind = p[4:8].decode('latin1', errors='replace')
        ver = struct.unpack_from('<I', p, 8)[0]

        # Parse chunks
        chunks = []
        i = 16
        while i + 8 <= len(p):
            tag_bytes = p[i:i + 4]
            if not all(0x20 <= c < 0x7F for c in tag_bytes):
                break
            tag = tag_bytes.decode('latin1')
            val = struct.unpack_from('<I', p, i + 4)[0]
            if tag in ('DSIZ', 'DATA'):
                chunks.append((tag, i + 4, val))
                i += 8
                continue
            if i + 8 + val > len(p):
                break
            data = p[i + 8:i + 8 + val]
            chunks.append((tag, i + 8, data))
            i += 8 + val

        entries.append({'kind': kind, 'chunks': chunks})

    return entries


def _zkn_chunk_text(data):
    """Decode chunk data bytes to text."""
    if isinstance(data, int):
        return str(data)
    try:
        return data.decode('cp932', errors='replace').rstrip('\x00')
    except Exception:
        return f'<{len(data)} bytes>'


def _zkn_entry_chunks(entry):
    """Return chunks as [(tag, data)] from either format.

    compdata_index.load_zkn() returns {'kind', 'chunks': [(tag, off, data)]}
    Builder's load_zkn() returns {'kind', 'fields': {tag: text}}
    """
    if 'chunks' in entry:
        return [(tag, data) for tag, off, data in entry['chunks']]
    if 'fields' in entry:
        return list(entry['fields'].items())
    return []


def zkn_entry_name(entry):
    """Get the display name from a zkn entry.

    ROBO: RBTN chunk = mech name
    CHAR: CHFN chunk = character name (first name)
    KYWD: WORD chunk = keyword
    """
    for tag, data in _zkn_entry_chunks(entry):
        if tag in ('RBTN', 'CHFN', 'WORD'):
            if isinstance(data, bytes):
                return _zkn_chunk_text(data)
            return str(data)
    return ''


def zkn_entry_series(entry):
    """Get the series/franchise from a zkn entry (PRDC chunk)."""
    for tag, data in _zkn_entry_chunks(entry):
        if tag == 'PRDC':
            if isinstance(data, bytes):
                return _zkn_chunk_text(data)
            return str(data)
    return ''


def zkn_entry_description(entry):
    """Get the description from a zkn entry (DSCR or DSC2 chunk)."""
    for tag, data in _zkn_entry_chunks(entry):
        if tag in ('DSCR', 'DSC2'):
            if isinstance(data, bytes):
                return _zkn_chunk_text(data)
            return str(data)
    return ''


def zkn_entry_all_fields(entry):
    """Get all text fields from a zkn entry as a dict."""
    fields = {}
    for tag, data in _zkn_entry_chunks(entry):
        if isinstance(data, bytes):
            fields[tag] = _zkn_chunk_text(data)
        else:
            fields[tag] = str(data)
    return fields


def extract_zkn_entries(kw_path, pt_path, rt_path):
    """Load all three encyclopedia files and return structured entries.

    Returns:
      robo_entries: list of zkn entry dicts (ROBO)
      char_entries: list of zkn entry dicts (CHAR)
      kwd_entries: list of zkn entry dicts (KYWD)
    """
    robo = load_zkn(rt_path)
    char = load_zkn(pt_path)
    kwd = load_zkn(kw_path)
    return robo, char, kwd


if __name__ == '__main__':
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            '..', 'local', 'inputs', 'data')
    cd_path = os.path.join(data_dir, 'compdata.bn')

    result = extract_all(cd_path)
    print(f"Weapons: {len(result['weapons'])}")
    print(f"Mechs: {len(result['mechs'])}")
    print(f"Mech→weapon links: {len(result['mech_weapons'])}")
    print(f"Weapon display names: {len(result['weapon_display'])}")
    print(f"Unit display names: {len(result['unit_display'])}")
    print(f"Title display names: {len(result['title_display'])}")

    # Show grouped mech→weapons
    grouped = group_mech_weapons(result['mech_weapons'])
    print(f"\nGrouped mechs: {len(grouped)}")
    print("\n=== First 5 grouped mechs ===")
    for name, data in list(grouped.items())[:5]:
        print(f"\n{name}: {len(data['configs'])} configs, {len(data['weapons'])} unique weapons")
        for w in data['weapons'][:5]:
            print(f"  {w}")
        if len(data['weapons']) > 5:
            print(f"  ... +{len(data['weapons'])-5} more")

    # Encyclopedia
    kw = os.path.join(data_dir, 'MtVZknKW.bin')
    pt = os.path.join(data_dir, 'MtVZknPt.bin')
    rt = os.path.join(data_dir, 'MtVZknRt.bin')
    robo, char, kwd = extract_zkn_entries(kw, pt, rt)
    print(f"\nEncyclopedia: ROBO={len(robo)}, CHAR={len(char)}, KYWD={len(kwd)}")

    # Show series data
    print("\n=== First 5 ROBO entries (series data) ===")
    for e in robo[:5]:
        name = zkn_entry_name(e)
        series = zkn_entry_series(e)
        desc = zkn_entry_description(e)
        print(f"  {name} | series={series!r} | desc={desc[:40]!r}")

    print("\n=== First 5 CHAR entries (series data) ===")
    for e in char[:5]:
        name = zkn_entry_name(e)
        series = zkn_entry_series(e)
        desc = zkn_entry_description(e)
        print(f"  {name} | series={series!r} | desc={desc[:40]!r}")
