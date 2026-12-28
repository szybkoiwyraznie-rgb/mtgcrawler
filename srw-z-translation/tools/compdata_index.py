# -*- coding: utf-8 -*-
"""SRW Z COMPDATA.BN index extractor — the REAL index structures.

COMPDATA.BN decompresses (banlz) to one big record. Within that record:

  WEAPON RECORDS (one dense array from 0x328c0)
    Each record = 36 bytes (9 u32 words):
      w[0] = flags/small ints, w[1] = short weapon name pointer,
      w[2] = long weapon name pointer (same string for most records,
      a different, fuller name for ~480), w[3] low byte = slot index
      inside the owning mech's list (bit 6 = combination weapon),
      w[4]..w[8] = stats.
    Per-mech lists are consecutive runs: the slot index strictly
    increases inside a list (gaps = empty slots) and resets at each
    new list. 2962 records, 714 lists on the vanilla disc.

  MECH RECORDS (region starts 0x4cae4)
    Each record = 68 bytes (17 u32 words):
      w[0]  = pointer to mech name in string pool
      w[1]  = HP (round hundreds — NOT a weapon pointer; measured,
      the same values recur across unrelated mechs)
      w[16] = sequential record number (table is 806 records)
    Mech->list assignment is ordinal (lists follow mech-table order)
    with 92 list-less records; see link_mech_weapons.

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

    Returns a list of dicts: {pos, name, name_long, slot, combo, words}
    where name is the short (selection-screen) name (word 1),
    name_long the long name (word 2; equal to name for most records),
    slot is word3 & 0x3f (position inside the owner's list, gaps =
    empty weapon slots) and combo is word3 bit 6.

    The grid phase is anchored on the first Mazinger Z weapon record
    at record offset 0x32c44 (measured): the longest run of stride-36
    positions whose word 1 resolves to a short pool string, starting
    at or after WEAPON_BASE. 2962 records on the vanilla disc.
    """
    def _name_at(pos, word):
        if pos < 0 or pos + WEAPON_REC_STRIDE > len(rec):
            return None
        v = struct.unpack_from('<I', rec, pos + 4 * word)[0]
        name = resolve(v)
        if name and len(name) < 50 and '\n' not in name and name != 'ダミー':
            return name
        return None

    anchor_phase = 0x32C44 % WEAPON_REC_STRIDE
    start0 = WEAPON_BASE + ((anchor_phase - WEAPON_BASE) % WEAPON_REC_STRIDE)
    best = []
    run = []
    pos = start0
    while pos + WEAPON_REC_STRIDE <= len(rec):
        if _name_at(pos, 1) is not None:
            run.append(pos)
        else:
            if len(run) > len(best):
                best = run
            run = []
        pos += WEAPON_REC_STRIDE
    if len(run) > len(best):
        best = run
    weapons = []
    for pos in best:
        words = [struct.unpack_from('<I', rec, pos + i * 4)[0]
                 for i in range(9)]
        short = _name_at(pos, 1)
        long = _name_at(pos, 2) or short
        weapons.append({
            'pos': pos,
            'name': short,
            'name_long': long,
            'slot': words[3] & 0x3F,
            'combo': bool(words[3] & 0x40),
            'words': words,
        })
    return weapons


def segment_weapon_lists(weapons):
    """Split the flat weapon array into per-mech lists.

    A new list starts where the slot index does not increase
    (slot <= previous slot): slot numbers strictly increase inside a
    list, with gaps where weapon slots are empty. 714 lists on the
    vanilla disc.
    """
    segments = []
    cur = []
    prev_slot = None
    for w in weapons:
        if prev_slot is not None and w['slot'] <= prev_slot:
            segments.append(cur)
            cur = []
        cur.append(w)
        prev_slot = w['slot']
    if cur:
        segments.append(cur)
    return segments


def extract_mech_records(rec, resolve, weapons=None):
    """Extract the mech (unit) table: 68-byte records from MECH_REC_START.

    The table is a clean sequential run: word 16 is the record number
    (1, 2, 3, ...); the run ends at the first mismatch. 806 records on
    the vanilla disc. Word 0 is the name pool pointer; word 1 is HP
    (kept under the historical key 'weapon_offset' — it is NOT a
    weapon list pointer; see link_mech_weapons).
    """
    mechs = []
    pos = MECH_REC_START
    expected = 1
    while pos + MECH_REC_STRIDE <= len(rec):
        words = [struct.unpack_from('<I', rec, pos + i * 4)[0]
                 for i in range(17)]
        if words[16] != expected:
            break
        mechs.append({
            'pos': pos,
            'name': resolve(words[0]),
            'name_ptr': words[0],
            'words': words,
            'weapon_offset': words[1],
            'index': expected,
        })
        expected += 1
        pos += MECH_REC_STRIDE
    return mechs


# Ordinal-alignment anchors (mech record no. -> weapon list no.), each
# verified by a signature weapon belonging to that mech (Mazinger Z's
# ブレストファイヤー lists, Zambot 3's ザンボット・ブロー lists, Turn A's
# 月光蝶, Big O zone via soft pairs...). Drift = mech_no - list_no.
_ALIGN_ANCHORS = {
    1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 10,
    11: 11, 12: 12, 13: 13, 14: 14, 15: 15, 16: 16,
    34: 34, 35: 35, 36: 36, 37: 37, 38: 38, 45: 39, 61: 55,
    63: 57, 64: 58, 65: 59, 66: 60, 67: 61,
    102: 91, 103: 92, 104: 93, 105: 94, 106: 95, 107: 96, 117: 105,
    128: 111, 129: 112, 130: 113, 131: 114,
    318: 300, 319: 301, 327: 308,
}
_ALIGN_SOFT = {
    (348, 330): 40, (349, 330): 40, (350, 330): 40,
    (391, 374): 40, (392, 374): 40, (393, 374): 40,
    (575, 546): 40, (576, 546): 40, (577, 546): 40,
    (578, 546): 40, (579, 546): 40,
}
_ALIGN_DRIFT_PTS = [(16, 0), (38, 0), (45, 6), (63, 6), (102, 11),
                    (117, 12), (128, 17), (318, 18), (327, 19),
                    (349, 19), (577, 31)]

# Explicit mech -> weapon-list overrides for the tail, where the
# weapon table order diverges from the mech table order (verified
# against ZKN encyclopedia weapon mentions). Value 0 = the mech
# record has no weapon list of its own. Overridden mechs/segments
# are removed from the DP pool in _align_mech_segments. Two blocks
# are affected: (a) Aquarion main forms — their big lists sit before
# the Geo block in the weapon table while the mech records follow
# Geo; (b) everything from Nirvash the END (714) to the end of the
# table, where the true drift is 75-92, not the ~40 extrapolated
# from the last anchor at 577. Family blocks in (b) line up 1:1 at
# constant drift 78 (Balgola 16=16, Gunleon 5=5, Chaos 52=52).
_ALIGN_OVERRIDES = {
    # Aquarion main forms (ZKN signatures: ソーラー拳/星空剣/
    # ルナティックアーチェリー big lists, segs 592-597).
    643: 592, 644: 593, 645: 594, 646: 595, 647: 596, 648: 597,
    # Nirvash the END (ZKN: バスクード・クライシス/ガグンドゥーラ;
    # 4 records share 3 lists).
    714: 639, 715: 640, 716: 641, 717: 641,
    # Tower State block: VC-10, airships x3, Ginga, AFX,
    # Spearheads x4, Hakucho, Skyfish, Antibody Coralians x3
    # (Coralians share the 空間消失 list).
    718: 642, 719: 643, 720: 644, 721: 645, 722: 646, 723: 647,
    724: 648, 725: 649, 726: 650, 727: 651, 728: 652, 729: 653,
    730: 654, 731: 654, 732: 654,
    # Balgola family (ZKN: 1号機=レイ・ストレイターレット,
    # 2号機=バーレイ・サイズ, 3号機=ジャック・カーバー,
    # 改=integrated lists with all signatures, Glory=ザ・グローリー・スター).
    733: 655, 734: 662, 735: 657, 736: 658, 737: 659, 738: 656,
    739: 660, 740: 663, 741: 667, 742: 664, 743: 665, 744: 666,
    745: 661, 746: 668, 747: 669, 748: 670,
    # Gunleon (ZKN: ライアット・ジャレンチ).
    749: 671, 750: 672, 751: 673, 752: 674, 753: 675,
    # Cornix / ??? / Rex Cornix (ビーク・キャノン block, by
    # elimination between Gunleon and Chaos Leone).
    754: 676, 755: 677, 756: 678,
    # Chaos Leone (バーン・レオン・グラップル) and Leo.
    757: 679, 758: 680, 759: 681, 760: 682, 761: 683, 762: 684,
    # Chaos Anguis and Anguis (ZKN: パイソン・シュート = seg 688).
    763: 685, 764: 686, 765: 687, 766: 688,
    # Chaos Capel / Eliphas / Capel (ファントム・ラッシュ family).
    767: 689, 768: 690, 769: 691, 770: 692, 771: 693, 772: 694,
    773: 695,
    # Lemures and Chaos Lemures (Ｄメールシュトローム family).
    774: 696, 775: 697, 776: 698, 777: 699, 778: 700, 779: 701,
    780: 702,
    # Shuroga (ZKN: 主武装は魔王剣・ディスキャリバー).
    781: 703, 782: 704, 783: 705, 784: 706,
    # Koukyu orbs: no weapon list.
    785: 0, 786: 0, 787: 0, 788: 0,
    # Rick Dias (クレイ・バズーカ = seg 707), Nemo x2, Garabagos.
    789: 707, 790: 708, 791: 709, 792: 710,
    # Spare slots 1-6: no list.
    793: 0, 794: 0, 795: 0, 796: 0, 797: 0, 798: 0,
    # Nike Kick Athena (ZKN: ３連ショットキャノン = seg 711),
    # Nike Kick Olson (ビームピストル = seg 712), Eliphas spare
    # record (ファントム family + ジャミング機能 = seg 713).
    799: 711, 800: 712, 801: 713,
    # Spare slots 10-13: no list; slot 14 takes the last list
    # (ダイザーフルパワー, drift 92 = 806-714).
    802: 0, 803: 0, 804: 0, 805: 0, 806: 714,
}


def _mech_core(name):
    """Kana run of a mech name (for name-substring evidence), or None."""
    if not name:
        return None
    kana = ''.join(ch for ch in name
                   if '\u3040' <= ch <= '\u309f'
                   or '\u30a0' <= ch <= '\u30ff'
                   or ch in '\u3005\u30fc')
    return kana if len(kana) >= 4 else None


def _interp_drift(i):
    pts = _ALIGN_DRIFT_PTS
    if i <= pts[0][0]:
        return float(pts[0][1])
    for (a, da), (b, db) in zip(pts, pts[1:]):
        if i <= b:
            return da + (db - da) * (i - a) / (b - a)
    (a, da), (b, db) = pts[-2], pts[-1]
    return db + (db - da) * (i - b) / (b - a)


def _align_mech_segments(mechs, segments):
    """Ordinal alignment mech config -> weapon list (see link_mech_weapons).

    Returns {mech_idx (1-based): segment_idx (1-based) or None}.
    Mechs listed in _ALIGN_OVERRIDES are assigned directly (0 = no
    list) and excluded from the DP pool, together with their
    segments; the DP then aligns the remaining sequences (drift
    penalty still uses original mech indices).
    """
    n, m = len(mechs), len(segments)
    align = {}
    used_segs = set()
    pool_mechs = []
    for idx in range(1, n + 1):
        if idx in _ALIGN_OVERRIDES:
            sj = _ALIGN_OVERRIDES[idx]
            align[idx] = sj or None
            if sj:
                used_segs.add(sj)
        else:
            pool_mechs.append(idx)
    pool_segs = [j for j in range(1, m + 1) if j not in used_segs]
    pn, pm = len(pool_mechs), len(pool_segs)
    mech_pos = {mi: k for k, mi in enumerate(pool_mechs)}
    seg_pos = {sj: k for k, sj in enumerate(pool_segs)}
    seg_names = [[w['name'] for w in seg] for seg in segments]
    w2seg = collections.defaultdict(set)
    for j, names_ in enumerate(seg_names):
        for wn in names_:
            w2seg[wn].add(j + 1)
    flat = list(w2seg)
    cand = [dict() for _ in range(pn)]
    for ci, mi in enumerate(pool_mechs):
        core = _mech_core(mechs[mi - 1].get('name'))
        if core:
            hits = collections.Counter()
            for wn in flat:
                if core in wn:
                    for sj in w2seg[wn]:
                        if sj in seg_pos:
                            hits[seg_pos[sj]] += 1
            for j, v in hits.items():
                cand[ci][j] = 1.0 + min(4, v)
    for (mi, sj), v in _ALIGN_SOFT.items():
        if mi in mech_pos and sj in seg_pos:
            k, j = mech_pos[mi], seg_pos[sj]
            cand[k][j] = cand[k].get(j, 1.0) + v
    for mi, sj in _ALIGN_ANCHORS.items():
        if mi in mech_pos and sj in seg_pos:
            cand[mech_pos[mi]][seg_pos[sj]] = 300.0
    gap_mech, gap_seg, dev_p = 5.0, 10.0, 0.3
    dp = [[0.0] * (pm + 1) for _ in range(pn + 1)]
    bt = [[0] * (pm + 1) for _ in range(pn + 1)]
    for i in range(1, pn + 1):
        dp[i][0] = dp[i - 1][0] - gap_mech
        bt[i][0] = 2
    for j in range(1, pm + 1):
        dp[0][j] = dp[0][j - 1] - gap_seg
        bt[0][j] = 3
    for i in range(1, pn + 1):
        ci = cand[i - 1]
        dpi, dpim = dp[i], dp[i - 1]
        mi = pool_mechs[i - 1]
        ed = _interp_drift(mi)
        for j in range(1, pm + 1):
            dev = dev_p * abs((mi - pool_segs[j - 1]) - ed)
            best = dpim[j - 1] + ci.get(j - 1, 1.0) - dev
            b = 1
            v = dpim[j] - gap_mech
            if v > best:
                best, b = v, 2
            v = dpi[j - 1] - gap_seg
            if v > best:
                best, b = v, 3
            dpi[j] = best
            bt[i][j] = b
    i, j = pn, pm
    while i > 0 or j > 0:
        b = bt[i][j] if i > 0 and j > 0 else (2 if i > 0 else 3)
        if i > 0 and j > 0 and b == 1:
            align[pool_mechs[i - 1]] = pool_segs[j - 1]
            i, j = i - 1, j - 1
        elif i > 0 and (j == 0 or b == 2):
            align[pool_mechs[i - 1]] = None
            i -= 1
        else:
            j -= 1
    return align


def link_mech_weapons(mechs, segments):
    """Assign each mech config its weapon list (short names).

    segments: output of segment_weapon_lists (list of lists of weapon
    record dicts). Returns [(mech, [short weapon names])] in mech
    order; configs without a list get an empty list.

    Method (measured on the vanilla disc): the 714 weapon lists follow
    mech-table order, but 92 of the 806 mech records have no list of
    their own. No mech-record field points at the list (word 1 is HP;
    every candidate offset was measured against the segment starts and
    refuted — shared values across unrelated mechs are HP coincidence),
    so the assignment is an ordinal alignment (dynamic programming)
    anchored on signature-weapon pairs (_ALIGN_ANCHORS/_ALIGN_SOFT,
    verified by weapons belonging to exactly that mech), with a capped
    name-substring bonus (list contains a weapon named after the mech)
    and a penalty for drift far from the anchor-interpolated curve.
    Regions where the weapon table order diverges from the mech
    table order (Aquarion main forms, and everything from Nirvash
    the END to the table end) are pinned by explicit overrides
    (_ALIGN_OVERRIDES, verified against ZKN encyclopedia weapon
    mentions) and excluded from the DP pool. In the remaining
    unanchored stretches (e.g. mech configs 675-713) it is the best
    ordinal fit — configs of the same mech may swap lists there,
    which does not affect the per-name grouped view
    (group_mech_weapons).
    """
    seg_names = [[w['name'] for w in seg] for seg in segments]
    align = _align_mech_segments(mechs, segments)
    out = []
    for idx, mech in enumerate(mechs, start=1):
        sj = align.get(idx)
        out.append((mech, list(seg_names[sj - 1]) if sj else []))
    return out


def mech_weapon_records(mechs, segments):
    """[(mech, [weapon record dicts])] in mech order, same alignment
    as link_mech_weapons. Used by the translator package builder to
    attribute every weapon record to its mech (04_bronie.md)."""
    align = _align_mech_segments(mechs, segments)
    out = []
    for idx, mech in enumerate(mechs, start=1):
        sj = align.get(idx)
        out.append((mech, list(segments[sj - 1]) if sj else []))
    return out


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
    segments = segment_weapon_lists(weapons)
    mech_weapons = link_mech_weapons(mechs, segments)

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
