#!/usr/bin/env python3
"""Build the translator handoff for SRW Z — same shape as the SRW Y package.

Extracts ALL text from the SRW Z game files (banlz-compressed, plain SJIS,
XOR-obfuscated encyclopedia, ELF text), groups them into scenes, battle
quotes, encyclopedia entries, spirits, and view tables, and renders
markdown files with Japanese text + empty PL: slots for the translator.

Output:
    build/plik_dla_tlumacza/README.md      the instruction (Polish)
    build/plik_dla_tlumacza/sceny.zip      one .md per group of scenes
    build/plik_dla_tlumacza/widoki.zip     all view tables
    build/plik_dla_tlumacza.zip            the single file the owner downloads

Usage:
    python3 tools/build_translator_package.py
"""
from __future__ import annotations

import bisect
import collections
import json
import os
import re
import shutil
import sys
import unicodedata
import zipfile
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import banlz  # noqa: E402

D = HERE / 'local' / 'inputs' / 'data'
OUT_DIR = HERE / 'build' / 'plik_dla_tlumacza'
OUT_ZIP = HERE / 'build' / 'plik_dla_tlumacza.zip'
LINES_PER_FILE = 8000
VERSION = 25
PROS_FILE = 'MtV_ProS.BIN'
PROS_NARRATION_FILE = '00_narracje_prologu.md'

KAGI = u'「'
PAREN = u'（'
JP = re.compile(u'[぀-ゟ゠-ヿ一-鿿]')

# Dialogue box (upstream apply_script.py / measure_limits_z.py, docs/LIMITY_Z.md):
# 3 lines x 34 columns; placeholders expand at runtime. There is NO global
# character budget for SRW Z scenes (the old flat 270 was copied from SRW Y,
# whose engine wraps text entirely differently) -- each element carries its
# own DISPLAY budget (3x34 minus brackets/tokens). The byte/slot budget
# stopped limiting the translator in v8: apply_pl_translation.py relocates
# over-slot rows at write time (upstream option 3), like SRW Y/OE.
BOX_WIDTH, BOX_LINES = 34, 3
EXPAND = {"$F": "x" * 14, "$n": "x" * 7, "$f": "x" * 7, "$l": "x" * 6}


def ecols(s: str) -> int:
    """Display columns exactly as vendored apply_script.py counts them."""
    for k, v in EXPAND.items():
        s = s.replace(k, v)
    return sum(2 if ord(c) > 0x2000 else 1 for c in s)


def jp_bytes(text: str) -> int:
    try:
        return len(text.encode("cp932"))
    except Exception:
        return len(text) * 2


def stage_limit_chars(row_text: str, slot: int) -> int:
    """Per-element PL character budget for a STAGE dialogue/narrative row.

    Display budget only: 3x34 columns - brackets - placeholder expansion.
    (v<=7 took min() with the in-place slot budget; dropped in v8 --
    apply_pl_translation.py relocates over-slot rows, upstream option 3,
    so story text is limited by the display box alone, as in SRW Y/OE.
    docs/LIMITY_Z.md §12.)
    """
    parts = row_text.split("\n")
    body = "\n".join(parts[1:]) if len(parts) > 1 else ""
    token_extra = sum(ecols(t) - len(t) for t in TOKEN_RE.findall(body))
    return max(0, BOX_LINES * BOX_WIDTH - 4 - token_extra)

# Game markup the translator must not touch.  Fullwidth ＜…＞ is NOT markup:
# those two characters are DRAWN (docs/LIMITY_Z.md §23) and only their
# CONTENT is translated.  The real inline markup is ASCII, a signed number
# between angle brackets (upstream: `<28>`, `<-5>`), which the renderer
# consumes before the font path ever sees it.
TOKEN_RE = re.compile(r'%[sd]|＠\d|％|＃|\{[^}]*\}|<-?\d+>|\$[A-Za-z][A-Za-z0-9]*'
                      r'|\[[A-Za-z]+\d*:?\]|《[^》]*》')

SPACE_RUN = re.compile(r'[ \t\u00a0\u2000-\u200a\u202f\u205f\u3000]+')


# ─── Text filters ───

def is_clean_text(s: str) -> bool:
    if not s or len(s) < 2:
        return False
    if any(ord(c) < 0x20 and c != '\n' for c in s):
        return False
    jp_chars = sum(1 for c in s if JP.match(c))
    ascii_chars = sum(1 for c in s if 0x20 <= ord(c) < 0x7F)
    total = len(s)
    if total < 5:
        return jp_chars >= total * 0.7
    real = jp_chars + ascii_chars
    return real >= total * 0.6


def is_speaker_name(name: str) -> bool:
    if not name or len(name) > 20:
        return False
    if name.startswith('$') or name.startswith('％'):
        return False
    if any(c in name for c in ['、', '。', '，', '「', '」', '（', '）', '《', '》', '\n']):
        return False
    return True


def normalize_text(s: str) -> str:
    lines = [SPACE_RUN.sub(' ', line).strip() for line in s.split('\n')]
    return '\n'.join(lines)


# ─── Extraction: banlz ───

def extract_banlz_rows(path: Path) -> list[dict]:
    with open(path, 'rb') as f:
        raw = f.read()
    items = list(banlz.decompress_all(raw))
    rows = []
    for idx, (hdr, data) in enumerate(items):
        if data is None:
            continue
        buf = bytes(data)
        i = 0
        while i < len(buf):
            j = buf.find(b'\x00', i)
            if j == -1:
                j = len(buf)
            seg = buf[i:j]
            if len(seg) > 1:
                try:
                    s = seg.decode('cp932')
                    if s.encode('cp932') == seg and JP.search(s):
                        if any(ord(c) < 0x20 and c != '\n' for c in s):
                            i = j + 1
                            continue
                        k = j
                        while k < len(buf) and buf[k] == 0:
                            k += 1
                        rows.append({'rec': idx, 'off': i, 'slot': k - i, 'text': s})
                except Exception:
                    pass
            i = j + 1
    return rows


def extract_plain_sjis_rows(path: Path) -> list[dict]:
    with open(path, 'rb') as f:
        raw = f.read()
    rows = []
    i = 0
    while i < len(raw):
        j = i
        seg_bytes = b''
        while j < len(raw) and raw[j] != 0 and len(seg_bytes) < 500:
            seg_bytes += bytes([raw[j]])
            j += 1
        if len(seg_bytes) > 1:
            try:
                s = seg_bytes.decode('cp932')
                if s.encode('cp932') == seg_bytes and JP.search(s):
                    if is_clean_text(s):
                        rows.append({'rec': 0, 'off': i, 'slot': j - i, 'text': s})
            except Exception:
                pass
        i = j + 1
    return rows


def extract_compdata_pool_rows(path: Path) -> list[dict]:
    """Extract all strings from the COMPDATA.BN string pool using pool.py."""
    try:
        import pool as pool_mod
    except ImportError:
        return []

    with open(path, 'rb') as f:
        raw = f.read()

    items = list(banlz.decompress_all(raw))
    rows = []
    for idx, (hdr, data) in enumerate(items):
        if data is None:
            continue
        rec = bytes(data)
        if len(rec) < pool_mod.POOL_HI:
            continue
        for start, text_bytes, slot_len in pool_mod.entries(rec):
            try:
                s = text_bytes.decode('cp932')
                if s.encode('cp932') == text_bytes and JP.search(s):
                    if is_clean_text(s):
                        rows.append({'rec': idx, 'off': start,
                                     'slot': slot_len, 'text': s})
            except Exception:
                pass
    return rows


def extract_elf_text_rows(path: Path) -> list[dict]:
    with open(path, 'rb') as f:
        raw = f.read()
    rows = []
    i = 0
    while i < len(raw):
        j = i
        seg_bytes = b''
        while j < len(raw) and raw[j] != 0 and len(seg_bytes) < 300:
            seg_bytes += bytes([raw[j]])
            j += 1
        if len(seg_bytes) >= 10:
            try:
                s = seg_bytes.decode('cp932')
                if s.encode('cp932') == seg_bytes:
                    jp_count = sum(1 for c in s if JP.match(c))
                    if jp_count >= len(s) * 0.7:
                        rows.append({'rec': 0, 'off': i, 'slot': j - i, 'text': s})
            except Exception:
                pass
        i = j + 1
    return rows


def get_record_names(path: Path) -> list[str]:
    with open(path, 'rb') as f:
        raw = f.read()
    items = list(banlz.decompress_all(raw))
    names = []
    for idx, (hdr, data) in enumerate(items):
        if data is None:
            names.append(f'rec{idx}')
            continue
        buf = bytes(data)
        m = re.search(rb'stg_\w+\.bin', buf)
        names.append(m.group().decode() if m else f'rec{idx}')
    return names


# ─── Encyclopedia (zukan) ───

ZKN_KEY = 0x5E
_ZKN_MAP = bytes(c if c in (0x00, ZKN_KEY) else c ^ ZKN_KEY for c in range(256))


def _deobf(b):
    return bytes(b).translate(_ZKN_MAP)


def parse_zkn_record(rec: bytes) -> dict | None:
    """Parse a ZKN encyclopedia record. Returns dict with parsed fields."""
    size = struct.unpack_from('<I', rec, 0x0C)[0]
    payload = rec[0x20:0x20 + size] if size > 0 and 0x20 + size <= len(rec) else b''
    if len(payload) < 16:
        return None
    p = _deobf(payload)
    magic, kind = p[0:4], p[4:8]
    ver = struct.unpack_from('<I', p, 8)[0]

    fields = {'magic': magic.decode('latin1'), 'kind': kind.decode('latin1'),
              'version': ver, 'fields': {}}

    i = 16
    while i + 8 <= len(p):
        tag = p[i:i + 4]
        if not all(0x20 <= c < 0x7F for c in tag):
            break
        val = struct.unpack_from('<I', p, i + 4)[0]
        name = tag.decode('latin1')
        if name in ('DSIZ', 'DATA'):
            i += 8
            continue
        if i + 8 + val > len(p):
            break
        data = p[i + 8:i + 8 + val]
        try:
            s = data.decode('cp932').rstrip('\x00')
            fields['fields'][name] = s
        except Exception:
            pass
        i += 8 + val
    return fields


def load_zkn(path: Path) -> list[dict]:
    """Load all encyclopedia entries from a ZKN file."""
    with open(path, 'rb') as f:
        raw = f.read()
    items = list(banlz.decompress_all(raw))
    entries = []
    for idx, (hdr, data) in enumerate(items):
        if data is None:
            continue
        result = parse_zkn_record(bytes(data))
        if result and result['fields']:
            result['index'] = idx
            entries.append(result)
    return entries


# ─── Spirits ───

SPIRIT_NAMES = [
    '勇気', '友情', '愛', '信義', '努力', '根性', '冷静', '祝福', '幸運', '激鉄',
    '鉄壁', '必中', '必殺', '決意', '威圧', '挑発', '漂泊', 'ニュータイプ',
    '予知', '加速', '命中', '回避', '防御', '攻撃', '先制', '連続', '決定', '金銭',
]


# The authoritative spirit/ability source: a record table in the boot ELF.
# Upstream measured it (verify_spirits.py, patch_spirit_abbrev.py):
#   VA 0x3FA290, stride 0x10 = [name_va, kanji_va, desc_va, ?]
# The 4th word is not a string pointer.  `kanji` is the single full-width cell
# used by the spirit band, and it is what tells a SPIRIT COMMAND (has a band
# cell) from a PILOT ABILITY (does not) - data, not a hand-maintained list.
#
# The v19 loader did not use this table: it scanned the string block
# (0x335e80-0x337600) with heuristics that required a MULTI-LINE description and
# skipped one-character names, so ~28 spirit commands (根性, 熱血, 魂, ひらめき,
# 鉄壁, 必中, 気合, 激励, 狙撃, 努力, 幸運, 応援, 祝福, 再動, 補給, 信頼, 絆,
# 不屈, 威圧, 鼓舞, 偵察, 幻惑, 希望, ...) never reached the package while their
# descriptions leaked into 05_umiejetnosci.md as stray ability rows.
# See docs/LIMITY_Z.md §26.
VBASE, FOFF = 0x100000, 0x1A80        # VA -> file offset for a flat ELF
SPIRIT_TABLE_VA = 0x3FA290
SPIRIT_TABLE_STRIDE = 0x10
SPIRIT_TABLE_MAX = 64
_VA_RANGE = (0x100000, 0x2000000)     # anything inside the loaded image
_SPIRIT_PLACEHOLDER = ('－－', '？？？？', '---', '???')


def elf_string(raw: bytes, va: int) -> str | None:
    """NUL-terminated cp932 string at a virtual address (None if implausible)."""
    off = va - VBASE + FOFF
    if off < 0 or off >= len(raw):
        return None
    end = raw.find(b'\x00', off)
    if end < 0 or end == off or end - off > 200:
        return None
    try:
        return raw[off:end].decode('cp932')
    except UnicodeDecodeError:
        return None


def load_spirit_table(raw: bytes) -> list[dict]:
    """Read the ELF spirit/ability record table (name, kanji, description).

    Rows come back in table order.  The scan stops after two unreadable rows
    once at least one row has been read, so a short table in front of other
    data cannot swallow it.
    """
    rows, misses = [], 0
    for i in range(SPIRIT_TABLE_MAX):
        off = SPIRIT_TABLE_VA - VBASE + FOFF + i * SPIRIT_TABLE_STRIDE
        if off + SPIRIT_TABLE_STRIDE > len(raw):
            break
        name_va, kanji_va, desc_va, _x = struct.unpack_from('<4I', raw, off)
        name = elf_string(raw, name_va)
        desc = elf_string(raw, desc_va)
        lo, hi = _VA_RANGE
        if (not name or not desc or not (lo <= name_va < hi)
                or not (lo <= desc_va < hi)
                or not (kanji_va == 0 or lo <= kanji_va < hi)):
            misses += 1
            if rows and misses >= 2:
                break
            continue
        misses = 0
        if name.strip() in _SPIRIT_PLACEHOLDER:
            continue
        rows.append({
            'name': name,
            'kanji': elf_string(raw, kanji_va) or '',
            'text': desc,
            'off': name_va,
            'index': i,
            # every row of this table is a spirit command; the pilot
            # abilities come from the string block instead
            'kind': 'spirit',
        })
    return rows


def _scan_spirit_block(raw: bytes) -> list[dict]:
    """Fallback: name/description pairs straight out of the skills block.

    NOTE the addressing: 0x335E50-0x337740 are FILE OFFSETS, not virtual
    addresses (upstream's `ui_batch2.py` / `elf_ui_en.py` list them the same
    way - the VA of "底力" is 0x434470, its file offset 0x335EF0).  Going
    through the VA mapping here reads code and yields mojibake.

    Used for the pilot abilities, which are not in the record table.  Unlike
    the v19 version it keeps one-character names and single-line
    descriptions.
    """
    start, end = 0x335E50, 0x337740
    strings = []
    off = start
    while off < end:
        nul = raw.find(b'\x00', off, end)
        if nul < 0:
            break
        if nul > off:
            try:
                strings.append((off, raw[off:nul].decode('cp932')))
            except UnicodeDecodeError:
                pass
        off = nul + 1
    rows = []
    for i in range(len(strings) - 1):
        off, s1 = strings[i]
        _o2, s2 = strings[i + 1]
        if not (1 <= len(s1) <= 8) or not JP.search(s1):
            continue
        if '\n' in s1 or any(c in s1 for c in '（）。、「」'):
            continue
        if len(s2) < 4 or not JP.search(s2):
            continue
        rows.append({'name': s1, 'kanji': '', 'text': s2, 'off': off,
                     'index': len(rows), 'kind': 'ability'})
    return rows


def spirit_rows_from_elf(raw: bytes) -> list[dict]:
    """Return the complete, de-duplicated spirit/ability table.

    The record table is authoritative for spirit commands.  Pilot abilities
    are the remaining name/description pairs in the string block.  Alias rows
    are not abilities: a description must end in a sentence full stop.  The
    ``used`` set is updated while scanning so duplicate aliases cannot enter
    through a second path.

    Keep this function in the builder as the single source used both by the
    standalone extractor and by the package builder.  Otherwise the two tools
    silently disagree about which ELF rows belong in the package.
    """
    commands = load_spirit_table(raw)
    used = {r['name'] for r in commands} | {r['text'] for r in commands}
    abilities = []
    for row in _scan_spirit_block(raw):
        if row['name'] in used or row['text'] in used:
            continue
        if not row['text'].rstrip().endswith('。'):
            continue
        used.add(row['name'])
        abilities.append(dict(row, kind='ability'))
    rows = commands + abilities
    for index, row in enumerate(rows):
        row['index'] = index
    return rows


def _legacy_spirit_seed(path: Path) -> list[dict]:
    """Return the old block-pairing seed used to preserve element numbers.

    This is deliberately only a compatibility seed for the initial 05/06
    rendering.  It is not the source of the final spirit list: the final pass
    below merges ``spirit_rows_from_elf()`` and retires duplicate 05 rows.
    Keeping the seed order avoids renumbering elements that translators have
    already worked on since v20.
    """
    raw = path.read_bytes()
    start, end = 0x335e80, 0x337600
    strings = []
    pos = start
    while pos < end:
        str_end = raw.find(b'\x00', pos, end)
        if str_end == -1:
            break
        if str_end > pos:
            try:
                strings.append((pos, raw[pos:str_end].decode('cp932')))
            except UnicodeDecodeError:
                pass
        pos = str_end + 1

    spirits = []
    for i in range(len(strings) - 2):
        _, s1 = strings[i]
        _, s2 = strings[i + 1]
        _, s3 = strings[i + 2]
        if not (len(s1) <= 8 and JP.search(s1) and '\n' not in s1):
            continue
        if any(c in s1 for c in ['（', '）', '「', '」', '、', '。', '，']):
            continue
        if len(s1) == 1 and i > 0:
            prev = strings[i - 1][1]
            if len(prev) >= 2 and JP.search(prev) and '\n' not in prev:
                continue
        desc = s3 if len(s2) == 1 else s2
        if len(desc) > 10 and '\n' in desc:
            spirits.append({'name': s1, 'off': strings[i][0], 'text': desc})
    return spirits


def load_spirits(path: Path) -> tuple[list[dict], list[dict]]:
    """Load the complete spirit/ability table and UI descriptions from ELF."""
    raw = path.read_bytes()
    spirits = spirit_rows_from_elf(raw)
    commands = sum(row.get('kind') == 'spirit' for row in spirits)
    abilities = sum(row.get('kind') == 'ability' for row in spirits)
    print(f'  spirit table: {commands} spirit commands, '
          f'{abilities} pilot abilities from the string block')

    # Also get spirit descriptions from the ELF text segments.
    elf_rows = extract_elf_text_rows(path)
    spirit_descs = []
    for row in elf_rows:
        text = row['text']
        if any(kw in text for kw in ['精神ポイント', 'ＳＰ', '精神コマンド', '精神耐性']):
            spirit_descs.append(row)

    return spirits, spirit_descs


# ─── Rendering ───

def present(text: str | None) -> list[str]:
    if not text:
        return []
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\t', ' ')
    text = ''.join(char for char in text if unicodedata.category(char) != 'Cf')
    lines = [SPACE_RUN.sub(' ', line).strip() for line in text.split('\n')]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def render_text(first_prefix: str, text: str | None) -> list[str]:
    lines = present(text)
    if not lines:
        return [first_prefix.rstrip()]
    return [first_prefix + lines[0]] + [f'   {line}' for line in lines[1:]]


def tokens(text: str) -> list[str]:
    seen, found = set(), []
    for match in TOKEN_RE.findall(text or ''):
        if match not in seen:
            seen.add(match)
            found.append(match)
    return found


def token_lines(*texts: str) -> list[str]:
    """The `tokeny:` line for one element (empty when it has no tokens).

    Every element renders it - a name, a bio and a description can carry
    game markup just as well as a dialogue line can (e.g. the ASCII icon
    tokens `<28>` in the UI help texts).
    """
    found: list[str] = []
    for text in texts:
        for tok in tokens(text):
            if tok not in found:
                found.append(tok)
    return ['   tokeny: zachowaj dokładnie: ' + ', '.join(found)] if found else []


def parse_dialogue(text: str) -> tuple[str, str] | None:
    lines = text.split('\n')
    if len(lines) < 2:
        return None
    speaker = lines[0].strip()
    body = '\n'.join(lines[1:])
    if not body.startswith(KAGI):
        return None
    return speaker, body


def parse_narrative(text: str) -> tuple[str, str] | None:
    lines = text.split('\n')
    if len(lines) < 2:
        return None
    speaker = lines[0].strip()
    body = '\n'.join(lines[1:])
    if not body.startswith(PAREN):
        return None
    return speaker, body


def scene_limit(row_text: str, slot: int) -> str:
    """Per-element limit line.

    Choice menus are lists, not ordinary dialogue: each bracketed option
    must stay on its own line (upstream debracket_stage.py documents the
    same rule).  Showing only the usual 98-character budget would invite
    translations that the importer must reject for splitting an option.
    """
    body = row_text.split('\n')[1:]
    if (len(body) >= 2
            and all(line.startswith(KAGI) and line.rstrip().endswith('」')
                    for line in body)):
        n_lines = len(body)
        return (f'menu: {n_lines} osobne linie; każda para 「」 w swojej '
                f'linii, maks. {BOX_WIDTH} kolumn na linię')
    return f'do {stage_limit_chars(row_text, slot)} znaków'


# ─── Scenes ───

def load_scenes() -> list[dict]:
    path = D / 'stage.bin'
    if not path.is_file():
        raise SystemExit(f'brak {path}')
    rec_names = get_record_names(path)
    rows = extract_banlz_rows(path)
    scenes: dict[str, dict] = {}
    for row in rows:
        rec_idx = row['rec']
        name = rec_names[rec_idx] if rec_idx < len(rec_names) else f'rec{rec_idx}'
        scene = scenes.setdefault(name, {'key': name, 'rows': [], 'rec': rec_idx})
        scene['rows'].append(row)
    for scene in scenes.values():
        scene['rows'].sort(key=lambda r: r['off'])
        scene['lines'] = len(scene['rows'])
        speakers = set()
        for row in scene['rows']:
            parsed = parse_dialogue(row['text'])
            if parsed and is_speaker_name(parsed[0]):
                speakers.add(parsed[0])
            else:
                parsed_n = parse_narrative(row['text'])
                if parsed_n and is_speaker_name(parsed_n[0]):
                    speakers.add(parsed_n[0])
        scene['participants'] = sorted(speakers)
    return sorted(scenes.values(), key=lambda s: s['key'])


# ─── Scenario chronology (gameplay order) ────────────────────────────────
# Derived from the game's own scenario chart in COMPDATA.BN (48-byte
# structs at record offset 0x5E150; see compdata_index.
# extract_scenario_chart): 185 entries, entry n <-> STAGE record n+1.
# Story structure (chart episode numbers, branch records with
# byte7=0x63 stored after the main table, cross-checked against the
# Akurasu timeline split map):
#   * opening choice: Setsuko eps 1-9 (entries 0-11), Rand eps 1-9
#     (entries 12-21); shared story from ep. 10 (entry 22)
#   * ep. 15 split Pacific/Gallia: briefing+select records are entries
#     153-155 (recs 154-156); Pacific eps 16-19 = entries 28-32,
#     Gallia eps 16-19 = entries 33-38. Both passes are played; the
#     game lets the player choose which goes first.
#   * eps 21-25 protagonist variants (two records per episode)
#   * eps 26-40 two branch passes (entries 49-71 and 72-100); splits
#     at ep. 32: Gibraltar/Border on pass A (entries 156-158 = recs
#     157-159), Renton/Ships on pass B (entries 159-161 = recs
#     160-162). Again both passes are played, order chosen in game.
#   * eps 41-47 shared, with short branch-copy records (entries
#     162-179) belonging to stages id 33/39/81/82/83/97/102/103/105,
#     placed right after the stage they belong to.
#   * ep. 48+ ZEUTH/ZAFT split: entries 111-119 (ZEUTH eps 48-53),
#     entries 120-152 (ZAFT eps 48-60); the shorter ZEUTH pass ends
#     at ep. 53, the finale eps 54-60 are in the ZAFT pass.
#   * records 181-204 have no (or only empty) chart entries: 181-184
#     are "???" chart slots with near-empty records, 185 = guidance
#     scenario (entry 184), 186 = second guidance record, 187-202 =
#     empty padding records, 203-204 = off-chart tail records.
CHRONOLOGY = (
    [0]                                   # rec0: system texts
    + [185, 186]                          # guidance (tutorial) scenarios
    + list(range(1, 23))                  # opening: Setsuko 1-9, Rand 1-9
    + list(range(23, 29))                 # shared eps 10-15
    + [154, 155, 156]                     # Pacific/Gallia split at ep.15
    + list(range(29, 40))                 # Pacific eps 16-19, Gallia 16-19
    + [40, 163, 164]                      # ep.20 + its branch copies
    + list(range(41, 50))                 # eps 21-25 (protagonist variants)
    + [165, 166]                          # id39 branch copies (ep.25)
    + list(range(50, 58))                 # branch pass A eps 26-32
    + [157, 158, 159]                     # Gibraltar/Border split at ep.32
    + list(range(58, 73))                 # branch pass A eps 33-40
    + list(range(73, 85))                 # branch pass B eps 26-32
    + [160, 161, 162]                     # Renton/Ships split at ep.32
    + list(range(85, 102))                # branch pass B eps 33-40
    + [102, 103, 104, 105, 106, 107, 108, 109, 167, 168,
       110, 169, 175, 111, 170, 176]      # eps 41-47 + branch copies
    + list(range(112, 121))               # ZEUTH eps 48-53
    + list(range(121, 135))               # ZAFT eps 48-55
    + [171, 172]                          # id97 branch copies
    + list(range(135, 141))               # ZAFT eps 55-58
    + [173, 174]                          # id102 branch copies
    + [141, 142]                          # id103
    + [177, 178]                          # id103 branch copies
    + list(range(143, 147))               # id104 ep.60 + id105
    + [179, 180]                          # id105 branch copies
    + list(range(147, 154))               # finale eps 59-60
    + [181, 182, 183, 184]                # empty "???" chart records
    + list(range(187, 205))               # off-chart tail records
)
assert sorted(CHRONOLOGY) == list(range(205)), 'CHRONOLOGY must cover recs 0..204'

SECTION_SYSTEM = ('00-system', 'System gry', 'system gry')
SECTION_TUTORIAL = ('01-samouczek', 'Samouczek (poza tabelą odcinków)',
                    'samouczek (poza fabułą)')
SECTION_TECHNICAL = ('14-techniczne', 'Rekordy techniczne (poza wykresem scenariusza)',
                     'poza wykresem scenariusza')


def _section_for_rec(rec: int) -> tuple[str, str, str]:
    """(file base, section title, route label) for a STAGE record."""
    if rec == 0:
        return SECTION_SYSTEM
    if rec in (185, 186):
        return SECTION_TUTORIAL
    if 1 <= rec <= 12:
        return ('02-prolog-setsuko', 'Prolog — trasa Setsuko',
                'Setsuko (prolog)')
    if 13 <= rec <= 22:
        return ('03-prolog-rand', 'Prolog — trasa Rand', 'Rand (prolog)')
    if 23 <= rec <= 28:
        return ('04-wspolna-odc-10-15', 'Wspólna fabuła — odcinki 10–15',
                'wspólna fabuła')
    if rec in (154, 155, 156):
        return ('05-pacyfik-odc-16-19', 'Rozgałęzienie Pacyfik — odcinki 16–19',
                'rozgałęzienie Pacyfik/Gallia (wybór)')
    if 29 <= rec <= 33:
        return ('05-pacyfik-odc-16-19', 'Rozgałęzienie Pacyfik — odcinki 16–19',
                'Pacyfik')
    if 34 <= rec <= 39:
        return ('06-gallia-odc-16-19', 'Rozgałęzienie Gallia — odcinki 16–19',
                'Gallia')
    if rec in (163, 164, 165, 166):
        return ('07-wspolna-odc-20-25', 'Wspólna fabuła — odcinki 20–25',
                'wspólna fabuła — scena rozgałęzienia')
    if 40 <= rec <= 49:
        return ('07-wspolna-odc-20-25', 'Wspólna fabuła — odcinki 20–25',
                'wspólna fabuła')
    if rec in (157, 158, 159):
        return ('08-sciezka-a-odc-26-32',
                'Ścieżka A — odcinki 26–32 i wybór Gibraltar/pogranicze',
                'rozgałęzienie Gibraltar/pogranicze (wybór)')
    if 50 <= rec <= 57:
        return ('08-sciezka-a-odc-26-32',
                'Ścieżka A — odcinki 26–32 i wybór Gibraltar/pogranicze',
                'ścieżka A (rozgałęzienie odc. 26–40)')
    if 58 <= rec <= 72:
        return ('09-sciezka-a-odc-33-40', 'Ścieżka A — odcinki 33–40',
                'ścieżka A (rozgałęzienie odc. 26–40)')
    if rec in (160, 161, 162):
        return ('10-sciezka-b-odc-26-40',
                'Ścieżka B — odcinki 26–40 i wybór Renton/statki',
                'rozgałęzienie Renton/statki (wybór)')
    if 73 <= rec <= 101:
        return ('10-sciezka-b-odc-26-40',
                'Ścieżka B — odcinki 26–40 i wybór Renton/statki',
                'ścieżka B (rozgałęzienie odc. 26–40)')
    if rec in (167, 168, 169, 170, 175, 176):
        return ('11-wspolna-odc-41-47', 'Wspólna fabuła — odcinki 41–47',
                'wspólna fabuła — scena rozgałęzienia')
    if 102 <= rec <= 111:
        return ('11-wspolna-odc-41-47', 'Wspólna fabuła — odcinki 41–47',
                'wspólna fabuła')
    if 112 <= rec <= 120:
        return ('12-zeuth-odc-48-53', 'Rozgałęzienie ZEUTH — odcinki 48–53',
                'ZEUTH (rozgałęzienie)')
    if rec in (171, 172, 173, 174, 177, 178, 179, 180):
        return ('13-zaft-odc-48-60',
                'Rozgałęzienie ZAFT (domyślne) — odcinki 48–60',
                'ZAFT (domyślne) — scena rozgałęzienia')
    if 121 <= rec <= 153:
        return ('13-zaft-odc-48-60',
                'Rozgałęzienie ZAFT (domyślne) — odcinki 48–60',
                'ZAFT (domyślne, rozgałęzienie)')
    return SECTION_TECHNICAL


def annotate_scenes(scenes: list[dict], chart: list[dict]) -> list[dict]:
    """Attach chart/chronology data to scenes and sort by gameplay order."""
    by_rec = {e['rec']: e for e in chart}
    id_counts = collections.Counter(e['stage_id'] for e in chart)
    order = {rec: i for i, rec in enumerate(CHRONOLOGY)}
    for scene in scenes:
        rec = scene['rec']
        entry = by_rec.get(rec)
        scene['chart'] = entry
        base, title, route = _section_for_rec(rec)
        scene['file_base'] = base
        scene['section_title'] = title
        scene['route'] = route
        note = ''
        if entry is not None:
            if 162 <= entry['entry'] <= 179:
                note = (f'scena rozgałęzienia przy odcinku {entry["episode"]} '
                        f'(w wykresie gry: id {entry["stage_id"]})')
            elif id_counts[entry['stage_id']] > 1 and entry['entry'] < 153:
                note = (f'wariant odcinka — w wykresie gry scena '
                        f'id {entry["stage_id"]} występuje '
                        f'{id_counts[entry["stage_id"]]} razy (wersje alternatywne)')
        elif rec == 186:
            note = 'drugi wariant samouczka (brak wpisu w wykresie odcinków)'
        elif 187 <= rec <= 202:
            note = 'prawie pusty rekord techniczny'
        elif rec >= 203:
            note = 'rekord poza wykresem scenariusza'
        scene['note'] = note
    scenes.sort(key=lambda s: order.get(s['rec'], 10000 + s['rec']))
    return scenes


def build_series_map(zkn_all):
    """Participant/robot name -> series title from ZKN encyclopedia (PRDC).

    Speakers in dialogue use short forms (ガロード, レントン), while ZKN
    CHFN holds full names (ガロード・ラン) and CHNN the short/nickname form,
    so register full name, nickname AND given name (before '・') as keys."""
    import compdata_index as cdi
    # Exact speaker forms only (full name CHFN / nickname CHNN). A key
    # claimed by several series (same-name doubles, e.g. Roberto in
    # Zeta vs Orguss) is ambiguous scene-by-scene, so it stays bare
    # instead of pointing at the wrong series.
    candidates: dict[str, set] = {}
    for e in zkn_all:
        if e.get('kind') in ('CHAR', 'ROBO'):
            series = cdi.zkn_entry_series(e)
            if not series:
                continue
            fields = e.get('fields', {}) or {}
            for key in (cdi.zkn_entry_name(e), fields.get('CHNN', '')):
                if key:
                    candidates.setdefault(key, set()).add(series)
    return {k: next(iter(v)) for k, v in candidates.items() if len(v) == 1}


def render_scene_block(seq: int, total: int, scene: dict, seen_lines: dict, name_to_series: dict) -> list[str]:
    entry = scene.get('chart')
    if entry is not None:
        ep_line = f'{entry["episode"]} „{entry["title"]}"'
    else:
        ep_line = '— (brak wpisu w wykresie odcinków)'
    lines = [f'## Scena {seq}/{total} — {scene["key"]}',
             f'- odcinek: {scene["key"]}',
             f'- trasa: {scene.get("route", "")}',
             f'- odcinek gry: {ep_line}',
             f'- linii: {scene["lines"]}']
    if scene.get('note'):
        lines.append(f'- uwagi: {scene["note"]}')
    if scene.get('participants'):
        lines.append('- uczestnicy:')
        for name in scene['participants']:
            series = name_to_series.get(name, '')
            lines.append(f'  - {name} ({series})' if series else f'  - {name}')
    lines.append('')

    for index, row in enumerate(scene['rows'], start=1):
        text = row['text']
        parsed_dlg = parse_dialogue(text)
        parsed_narr = parse_narrative(text)

        if parsed_dlg:
            speaker, body = parsed_dlg
            label_text = 'Dialog'
            jp = body
            kto = f'mówi: {speaker}' if speaker else ''
        elif parsed_narr:
            speaker, body = parsed_narr
            label_text = 'Narracja'
            jp = body
            kto = f'mówi: {speaker}' if speaker else ''
        else:
            continue

        if not jp:
            continue

        lines.append(f'{index}. [{label_text}]')
        if kto:
            lines.append(f'   {kto}')
        lines.append('   limit: ' + scene_limit(text, row['slot']))
        lines += render_text('   JP: ', jp)
        found = tokens(jp)
        if found:
            lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))

        repeat = seen_lines.get((label_text, speaker, jp))
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                         f'tłumaczenie dziedziczy się samo)')
            continue
        # A JP string is not a unique utterance: 「ワン！」 can be a dog
        # bark for one speaker and Kappei's "One!" for another.  Only
        # inherit a translation from the same speaker and element type;
        # different speakers must always get their own PL field.
        seen_lines[(label_text, speaker, jp)] = index

        lines.append('   PL:')
    lines += ['', '_koniec sceny_', '']
    return lines


def build_scene_files(scenes: list[dict], name_to_series: dict) -> dict[str, str]:
    groups: dict[str, list[dict]] = collections.OrderedDict()
    for scene in scenes:
        groups.setdefault(scene.get('file_base', '14-techniczne'), []).append(scene)

    files: dict[str, str] = {}
    total = len(scenes)
    seq = 0
    for base, group in groups.items():
        chunks, current, count = [], [], 0
        for scene in group:
            if current and count + scene['lines'] > LINES_PER_FILE:
                chunks.append(current)
                current, count = [], 0
            current.append(scene)
            count += scene['lines']
        if current:
            chunks.append(current)
        for number, chunk in enumerate(chunks):
            suffix = '' if len(chunks) == 1 else f'_{chr(ord("a") + number)}'
            seen_lines: dict = {}
            section_title = chunk[0].get('section_title', '') if chunk else ''
            lines = [f'# {base}{suffix} — SRW Z', '',
                     f'## {section_title}', '',
                     'Sceny w tym pliku są w kolejności rozgrywki (chronologia gry). '
                     'Trasa i odcinek gry każdej sceny są w jej nagłówku '
                     '(patrz `spis-scen.md`).',
                     'Format elementu: linia `mówi:` to tylko informacja, '
                     'kto mówi — nazwisk mówców NIE tłumaczysz '
                     '(pisownia w `00_postacie.md`). `JP:` to tekst do '
                     'przetłumaczenia, polski wpisujesz po `PL:` w jednej '
                     'linii (łamaniem linii 3×34 zajmują się narzędzia). '
                     'Nawiasów 「」 po `PL:` nie wpisuj — dopisuje je '
                     'narzędzie przy zapisie (limit już je uwzględnia). '
                     'Wyjątek: menu wyboru (JP: kilka linii w 「」) — w PL '
                     'zachowaj wszystkie pary 「」 w jednej linii; importer '
                     'rozdzieli je z powrotem na osobne linie opcji. '
                     'Powtórzenia dotyczą tylko tego samego mówcy i '
                     'identycznego JP — ten sam tekst u innego mówcy ma '
                     'własne `PL:`. '
                     '`limit:` to zmierzony budżet miejsca w grze '
                     '(patrz README pakietu).', '']
            for scene in chunk:
                seq += 1
                lines += render_scene_block(seq, total, scene, seen_lines, name_to_series)
            files[f'{base}{suffix}.md'] = '\n'.join(lines).rstrip() + '\n'
    return files


def render_index(scenes: list[dict], zkn_all: list[dict]) -> str:
    name_to_series = build_series_map(zkn_all)

    groups: dict[str, list[dict]] = collections.OrderedDict()
    for scene in scenes:
        groups.setdefault(scene.get('file_base', '14-techniczne'), []).append(scene)

    def seq_of(rec: int) -> object:
        for i, s in enumerate(scenes, start=1):
            if s['rec'] == rec:
                return i
        return '?'

    lines = ['# Spis scen — SRW Z', '',
             'Kolejność w tym spisie to **kolejność rozgrywki** (chronologia gry), '
             'odtworzona z wykresu scenariusza zapisanego w danych gry '
             '(tabela odcinków w COMPDATA.BN). Najpierw samouczek, potem prolog '
             'wybranej trasy (Setsuko albo Rand — odcinki 1–9), dalej wspólna '
             'fabuła. Przy rozgałęzieniach gra pozwala wybrać kolejność obu '
             'ścieżek, więc obie są tu wypisane kolejno i oznaczone: '
             'Pacyfik/Gallia (odc. 16–19), ścieżki A/B (odc. 26–40; wybory '
             'Gibraltar/pogranicze oraz Renton/statki), ZEUTH/ZAFT (od odc. 48). '
             'Sceny oznaczone „scena rozgałęzienia” w nagłówku to krótkie '
             'warianty przy danym odcinku. Rekordy bez wpisu w wykresie '
             '(samouczek, końcowe rekordy techniczne) są w sekcjach 01 i 14.',
             f'Przykłady z otwarcia: Scena {seq_of(1)} to odcinek 1 trasy Setsuko; '
             f'Scena {seq_of(13)} to odcinek 1 trasy Rand.',
             f'Numer sceny w nagłówku (`## Scena 12/{len(scenes)}`) jest numerem '
             'w tym spisie (kolejność chronologiczna).', '',
             '## Sekcje', '',
             '| plik | sekcja | scen | linii |', '|---|---|---|---|']
    for name, group in groups.items():
        title = group[0].get('section_title', '') if group else ''
        lines.append(f'| {name} | {title} | {len(group)} '
                     f'| {sum(s["lines"] for s in group)} |')
    lines += ['', '## Sceny', '',
              '| # | plik | trasa | odcinek | scena | tytuł | linii '
              '| uczestnicy (seria) |',
              '|---|-------|-------|---------|-------|-------|-------|'
              '---------------------|']
    for index, scene in enumerate(scenes, start=1):
        entry = scene.get('chart')
        ep = str(entry['episode']) if entry else '—'
        title = entry['title'] if entry else '—'
        parts_list = []
        for p in scene.get('participants', []):
            series = name_to_series.get(p, '')
            if series:
                parts_list.append(f'{p} ({series})')
            else:
                parts_list.append(p)
        parts = ', '.join(parts_list)
        lines.append(f'| {index} | {scene.get("file_base", "")} '
                     f'| {scene.get("route", "")} | {ep} | {scene["key"]} '
                     f'| {title} | {scene["lines"]} | {parts} |')
    return '\n'.join(lines) + '\n'

# ─── View files ───

VIEW_FILES = [
    ('00_postacie.md', 'Postacie', 'characters'),
    ('01_biosy.md', 'Biosy i opisy', 'bios'),
    ('02_cytaty_bitewne.md', 'Cytaty bitewne', 'battle_quotes'),
    ('03_roboty.md', 'Roboty — nazwy i serie', 'robots'),
    ('04_bronie.md', 'Bronie — wszystkie bronie z przypisaniem do mechów', 'weapons'),
    ('05_umiejetnosci.md', 'Umiejętności', 'skills'),
    ('06_spirity.md', 'Spirity (duchy)', 'spirits'),
    ('07_przedmioty.md', 'Przedmioty i części', 'items'),
    ('08_interfejs.md', 'Interfejs i UI', 'ui'),
    ('09_encyklopedia.md', 'Encyklopedia — terminy', 'keywords'),
    ('10_synopsy.md', 'Synopsy etapów', 'synopses'),
    ('11_nazwy_map.md', 'Nazwy map', 'map_names'),
]


SKILL_KW = ['移動力', '命中率', '回避率', '気力', '精神', 'ダメージ',
            '補正', '無効化', 'クリティカル', '援護', 'ヒット', 'サイズ差',
            'レベル', 'ＥＮ', 'ＨＰ', '能力']
UI_KW = ['選択', '確認', 'キャンセル', '決定', '戻る', 'メニュー', '一覧',
         '表示', '設定', 'セーブ', 'ロード', '終了', '開始', '続行', '入力']


def _sentence_like(text: str) -> bool:
    return (text.endswith(('。', '！', '？'))
            or 'ます。' in text or 'です。' in text)


def build_characters(zkn_entries, speakers):
    """Character list for 00_postacie.md / 01_biosy.md.

    Names from the ZKN CHAR encyclopedia (CHFN full name, CHNN alias,
    PRDC series, DSCR bio), plus scene speakers with no CHAR entry
    (generic soldiers/officers etc.)."""
    chars, seen_names = [], set()
    for e in zkn_entries:
        if e.get('kind') != 'CHAR':
            continue
        f = e.get('fields', {})
        name = (f.get('CHFN') or '').strip()
        if not name or name in seen_names:
            continue
        seen_names.add(name)
        alias = (f.get('CHNN') or '').strip()
        if alias == name or alias in ('', '－－－'):
            alias = ''
        desc = (f.get('DSCR') or f.get('DSC2') or '').strip()
        desc = '\n'.join(line.lstrip('　 ')
                          for line in desc.split('\n')).strip()
        if desc in ('', '－－－'):
            desc = ''
        chars.append({'name': name, 'alias': alias,
                      'series': (f.get('PRDC') or '').strip(), 'desc': desc})
    known = set(seen_names) | {c['alias'] for c in chars if c['alias']}
    for sp in speakers:
        if not sp or sp in known or sp == '？？？' or '$' in sp:
            continue
        known.add(sp)
        chars.append({'name': sp, 'alias': '', 'series': '', 'desc': ''})
    return chars


def _clean_desc(text: str) -> str:
    """Strip leading ideographic-space indentation from encyclopedia text."""
    return '\n'.join(line.lstrip('　 ')
                      for line in (text or '').split('\n')).strip()


def _piece_lines(index, label, jp_text, limit_text, seen, context=None):
    """One translatable piece (name or description) of a split entity.

    Uniform format: optional short context line(s) above `limit:`
    (read-only orientation; explained once at the top of the file),
    then JP (translate exactly this), then PL (Polish here)."""
    lines = [f'{index}. [{label}]']
    if context:
        lines.append(f'   {context}')
    lines.append(f'   limit: {limit_text}')
    lines += render_text('   JP: ', jp_text)
    lines += token_lines(jp_text)
    key = (label, jp_text)
    repeat = seen.get(key)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[key] = index
    lines.append('   PL:')
    return lines


def _name_limit_text(jp_name: str) -> str:
    """Advisory limit line for spelling-glossary names (00/series).

    ZKN name chunks are exact-length (measured: zero padding), so a
    byte cap from the JP field would force truncated Polish names.
    These elements are the spelling dictionary for the whole package;
    longer Polish names will need ZKN repacking at apply time."""
    return (f'pełna polska pisownia (pole JP ma tylko {jp_bytes(jp_name)} B; '
            f'bez sztywnego limitu — patrz nagłówek pliku)')


_STAT_START = ('移動力', '運動性', '照準値', '防御力', '回避率', '命中率',
               'ＨＰ', 'ＥＮ', '射程', '装甲', '弾数', '機動力', '視認性', '必殺')


def _desc_like(text: str) -> bool:
    return text.startswith(_STAT_START) or _sentence_like(text)


# ─── Name fields: measured on-screen budgets (Q15, 2026-12-29) ───
#
# These numbers are the widest value that still fits the FIELD the game
# draws the name in.  Sources are the upstream retro-trans SRW Z notes
# (same game build, measured on screen; see docs/LIMITY_Z.md §23):
#   * spirit-command column: the SP cost is drawn at a fixed ~91 px, and
#     seven glyphs already reach it ("Intuiti20n" in the screenshot).  Our
#     Polish glyphs advance 12 px, so 7 × 12 = 84 px < 91 px -> 7 characters.
#   * ability/skill names in the search grid: four fixed columns, ten
#     glyphs measured ("Assist Atk" clear, "Support Atk" runs into the next
#     column) -> 10 characters.
# Storage is a separate matter: these names are NUL-terminated ELF strings
# and the shortest of them sit in 8-byte slots (分析 = 4 B JP / 8 B slot,
# measured upstream), so a short name may grow to 7 characters in place.
# Anything longer than its slot is our problem at write time (relocation),
# never the translator's.
NAME_LIMIT_FLOOR = 7
NAME_LIMIT_CEIL = 10

# Header paragraphs for the two name-heavy view files.  Kept as constants so
# the mechanical package corrections (tools/repack_translator_package.py)
# reproduce exactly what a full rebuild writes.
SPIRITS_HEADER_NOTE = (
    'Nazwa dostaje JEDNĄ liczbę znaków, taką samą dla całej grupy — nie '
    'zależy od długości nazwy japońskiej. Komendy ducha (愛, 集中, 熱血…): '
    '7 znaków, bo tyle ma kolumna, w której gra rysuje koszt SP (91 px). '
    'Umiejętności pilota (底力, 援護攻撃, カウンター…): 10 znaków, bo tyle '
    'ma siatka wyszukiwania umiejętności. Liczba stoi w linii `limit:` przy '
    'każdym elemencie — bierzesz ją stamtąd. Polskie znaki są w połowie '
    'szerokości, czyli 1 znak = 1 kolumna.')
SKILLS_HEADER_NOTE = (
    'Nazwa umiejętności ma zawsze 10 znaków (siatka wyszukiwania '
    'umiejętności — cztery kolumny po dziesięć). Opisy w tym pliku to tekst '
    'panelu pomocy: 42 znaki w linii, maks. 4 linie — łam je na tyle samo '
    'linii co japoński.')


# One flat number per field - no per-name arithmetic (v20, owner feedback
# 2026-12-29: "I read it and I still do not know how many characters these
# fields get").  The translator reads the number off the element's `limit:`
# line; the wording says WHICH field, so the reason is never a mystery.
#
#   spirit commands  -> the spirit menu column, SP cost drawn at ~91 px   7
#   pilot abilities  -> the ability search grid, four columns of ten     10
#   mech names       -> full names, storage repacked (see below)         23
SPIRIT_COMMAND_LIMIT = 7
ABILITY_NAME_LIMIT = 10
SPIRIT_COMMAND_LIMIT_TEXT = (
    f'do {SPIRIT_COMMAND_LIMIT} znaków (komenda ducha — kolumna z kosztem SP)')
ABILITY_NAME_LIMIT_TEXT = (
    f'do {ABILITY_NAME_LIMIT} znaków (nazwa umiejętności — siatka wyszukiwania)')

# The spirit commands among the 36 records of the SLPS spirit/ability block
# (0x335e80-0x337600).  The rest of that block are pilot abilities, which the
# game draws in the ability grid instead of the spirit menu column.  Keep this
# list in one place: it is what makes 7 vs 10 decidable.
SPIRIT_COMMAND_NAMES = frozenset((
    '感応', '集中', '必中', '直感', 'ひらめき', '不屈', '鉄壁', '根性', 'ド根性', '幸運', '努力',
    'てかげん', '狙撃', '直撃', '加速', '迅速', '熱血', '魂', '覚醒', '愛', '勇気', '気合', '気迫',
    '激励', '偵察', '分析', '脱力', 'かく乱', '信頼', '友情', '絆', '祝福', '応援', '補給', '希望',
))

def spirit_name_limit_text(jp_name: str, kind: str | None = None) -> str:
    """`limit:` line for a spirit/ability name: 7 for a spirit command, 10 else.

    `kind` comes from the ELF record table ('spirit' when the row has a
    single full-width band cell).  Without it (e.g. when correcting an
    already built package) the name list above decides.
    """
    if kind == 'spirit':
        return SPIRIT_COMMAND_LIMIT_TEXT
    if kind is None and jp_name in SPIRIT_COMMAND_NAMES:
        return SPIRIT_COMMAND_LIMIT_TEXT
    return ABILITY_NAME_LIMIT_TEXT


# ─── Mech names: full Polish names (Q18, 2026-12-29) ───
#
# The 7-character budgets in `03_roboty.md` came from the JP NUL slot in the
# COMPDATA string pool, not from the screen: `百式` really does sit in an
# 8-byte cell.  The pool can be laid out again with every pointer rewritten
# (22,332 bytes of slack measured upstream; our tools/compdata_pool.py), so
# storage is no longer a reason to abbreviate - the owner wants full names.
# The only remaining ceiling is the screen: upstream's English build ships
# unit names up to 23 characters, and the widest JP unit name in this game is
# 15 characters (30 half-width columns), so 23 is the working budget.
# HYPOTHESIS until a PCSX2 check; see docs/LIMITY_Z.md §24.
MECH_NAME_LIMIT = 23


def mech_name_limit_text() -> str:
    """`limit:` line for a mech name element (full name, storage repacked)."""
    return (f'do {MECH_NAME_LIMIT} znaków (pełna nazwa; zapis '
            f'przepakujemy po naszej stronie)')


# ─── Weapon / item / map names: measured floors, not the JP slot (Q18/Q19) ───
#
# The JP-byte rule below was never a screen measurement: it was the size of the
# JP NUL slot, which is why 剣 (2 bytes) and 爪 (2 bytes) got a 2-character
# budget - less than any Polish word - and why a 3-character 月光蝶 could not
# become "Moonlight Butterfly".
#
# What the screens hold, measured on the game's own data (2026-12-29):
#   * weapon list column: the game itself ships 16-character JP short names
#     (フル・ウェポン・コンビネーション, シザーズ・ビームキャノン（連射）),
#     so the column is at least 16 full-width cells = 32 half-width columns;
#     the detail panel ships names up to 32 JP characters.
#   * part/item list: the game ships part names up to 20 JP characters, but the
#     list row is the narrow one; 12 half-width columns is what the shared pool
#     pays for (see the capacity note below).
#   * map names (MAPNAME.BIN): 256-byte records, longest JP name 13 characters,
#     so storage is not a constraint at all - 24 columns is the budget.
#
# Capacity: names live in the ONE COMPDATA string pool.  A tight repack of the
# pristine JP pool leaves 8 848 B free (tools/compdata_pool.py, measured on
# compdata.bn 144 990 B / record 524 032 B / 3 435 entries / 9 483 pointers).
# Worst-case growth for the chosen numbers, over unique names:
#   mech names @23   3 201 B
#   weapon names @20 2 635 B
#   item names @12   2 856 B
#   ---------------------------------
#   total            8 692 B  <= 8 848 B free
# Map names cost nothing (their own file).  Every field gets ONE number; a
# longer JP name keeps its own (always larger) byte budget.
WEAPON_NAME_LIMIT = 20
ITEM_NAME_LIMIT = 12
MAP_NAME_LIMIT = 24


def _name_floor_text(limit: int, jp: str, what: str) -> str:
    """One number per name element: the field floor, or a longer JP original.

    A floor, not a cap: a JP name that is already wider than the floor keeps
    its own byte budget (always larger), so no name loses room it had before.
    """
    n = jp_bytes(jp or '')
    if n > limit:
        # unchanged: this name already had more room than the field floor
        return f'do {n} znaków (długość oryginału JP w bajtach)'
    return f'do {limit} znaków ({what}; zapis przepakujemy po naszej stronie)'


def weapon_name_limit_text(jp: str = '') -> str:
    """`limit:` line for a weapon name element (list column + detail panel)."""
    return _name_floor_text(WEAPON_NAME_LIMIT, jp, 'pełna nazwa broni')


def item_name_limit_text(jp: str = '') -> str:
    """`limit:` line for a part/item name element (list row)."""
    return _name_floor_text(ITEM_NAME_LIMIT, jp, 'nazwa części')


def map_name_limit_text(jp: str = '') -> str:
    """`limit:` line for a map name element (own 256-byte record)."""
    n = jp_bytes(jp or '')
    if n > MAP_NAME_LIMIT:
        return f'do {n} znaków (długość oryginału JP w bajtach)'
    return (f'do {MAP_NAME_LIMIT} znaków (nazwa mapy; rekord 256 B — '
            f'miejsca jest dużo)')


# ─── Battle quotes: how the game breaks lines (Q21) ───
#
# Measured over the 23 703 srvc.bin quotes in the package: the game's own
# lines stay within 42 columns (full-width char = 2 columns); exactly four
# single-line originals are wider (44, 44, 48, 51) and those are the Japanese
# authors' own overruns.  Upstream's font work puts the renderer's column
# count at COLS=42 (12 px per column, docs/CUSTOM_FONT.md), so 42 is the
# game's line width, not a guess.  A quote's JP text has 1 line (16 219),
# 2 (7 481) or 3 (3) - so three lines are proven to fit, four are not.
#
# The byte budget and the width agree: a JP character is 2 B = 24 px and a
# Polish character is 1 B = 12 px, so a Polish text that fits its `limit:`
# is never wider than the Japanese original (checked: 23 682 of 23 703
# quotes have budget*12px <= JP width; 21 differ by one 12 px column).
QUOTES_HEADER_NOTE = (
    'Podział linii: `\\n` to wymuszony koniec linii w grze i liczy się jako '
    '1 znak z Twojego limitu. Łam tylko na granicy słów i tak, żeby żadna '
    'linia nie przekroczyła **42 znaków** — tyle ma najszersza linia, którą '
    'rysuje sama gra (z 23 703 cytatów `srvc.bin` 23 699 mieści się w 42 '
    'kolumnach; cztery japońskie oryginały mają 44–51 i to ich przeoczenia). '
    'Polski znak = 1 kolumna (czcionka 12 px, w połowie szerokości), więc '
    '42 znaki to dokładnie szerokość pola. Liczba linii: japoński oryginał '
    'ma 1 linię (16 219 cytatów), 2 (7 481) albo 3 (3) — **maksymalnie 3 '
    'linie**. Limit z linii `limit:` obejmuje cały cytat razem ze znakami '
    '`\\n`; nawiasy 「」 dokłada narzędzie, więc ich nie wpisujesz.')

WEAPONS_HEADER_NOTE = (
    'Nazwy broni: pełna nazwa, nie skrót. Slot japoński nie jest już limitem '
    f'— zapis przepakowuje nasze narzędzie. Granica {WEAPON_NAME_LIMIT} znaków '
    'bierze się z danych gry: sama gra wyświetla w kolumnie broni japońskie '
    'nazwy do 16 znaków pełnej szerokości (＝32 kolumny połówkowe), a panel '
    'szczegółów do 32 znaków JP. „Moonlight Butterfly” i „Lód” się mieszczą.')

ITEMS_HEADER_NOTE = (
    'Nazwy części: pełna nazwa zamiast skrótu wymuszonego slotem japońskim. '
    f'Granica {ITEM_NAME_LIMIT} znaków to wąski wiersz listy części; dłuższa '
    'nazwa japońska zachowuje własny budżet bajtowy (zawsze większy). Uwaga: '
    'ta grupa to nie tylko części — siedzą w niej też nazwy pilotów (318) '
    'i warianty z końcówką Ｓテキ (24), bo pochodzą z tej samej puli.')

MAPS_HEADER_NOTE = (
    'Nazwy map: własny plik MAP/MAPNAME.BIN, rekord 256 B na mapę. Limit '
    f'{MAP_NAME_LIMIT} znaków to szerokość pola nazwy; zapis mieści się '
    'w rekordzie bez przepakowywania.')

ROBOTS_HEADER_NOTE = (
    'Nazwy robotów: pełna polska nazwa, nie skrót. Slot japoński w pliku gry '
    f'nie jest już limitem — zapis przepakowuje nasze narzędzie. Granica '
    f'{MECH_NAME_LIMIT} znaków to najdłuższa nazwa jednostki wyświetlana '
    'w grze (wydanie EN upstreamu ma nazwy do 23 znaków); to hipoteza do '
    'potwierdzenia w PCSX2, więc trzymaj się jej.')


# The spirit band: one string per strip, one full-width (24 px) cell per
# spirit, drawn as a fixed-pitch row with the pilot's own spirits painted in
# white over the grey list (upstream patch_micro_glyphs.py).  These are not
# prose and not names - they cannot be translated cell by cell here, so the
# translator leaves them empty and they get a dedicated pass.
SPIRIT_STRIP_KANJI = frozenset('熱魂閃不鉄集必加迅覚手狙直幸努乱分')
SPIRIT_STRIP_LIMIT = ('nie dotyczy: ciąg komórek paska spiritów '
                      '(1 spiryt = 1 komórka 24 px) — zostaw puste, '
                      'obsłużymy to osobnym mechanizmem')


def is_spirit_strip(text: str) -> bool:
    """True for the 16/17-cell spirit-band strings (and their halves)."""
    body = (text or '').replace('／', '').replace('\n', '')
    return len(body) >= 8 and all(c in SPIRIT_STRIP_KANJI for c in body)


def categorize_view_rows(rows: list[dict], source: str,
                         exclude_names=()) -> dict[str, list[dict]]:
    """Route raw file strings into view categories.

    Principles (v9 rebuild): weapon/mech names are excluded (they live
    in 03_roboty/04_bronie from the index structures); any string with
    「」 is a quote wherever it lives (battle_quotes, pool-flagged when
    not from srvc.bin); SLPS remainder is abilities/spirits system text
    (skills); compdata remainder splits by shape into parts (items),
    part descriptions (items, labelled), and UI/misc sentences (ui).
    """
    cats: dict[str, list[dict]] = collections.defaultdict(list)
    exclude = set(exclude_names)
    for row in rows:
        text = row['text']
        if not is_clean_text(text):
            continue
        if any(ord(c) < 0x20 and c not in '\n\t' for c in text):
            continue
        if text in exclude:
            continue
        if source == 'HSFC':
            cats['synopses'].append(row)
            continue
        if source == 'mapname':
            cats['map_names'].append(row)
            continue
        if '「' in text:
            if source in ('srvc', 'compdata', 'SLPS'):
                row['pool_quote'] = source != 'srvc'
                cats['battle_quotes'].append(row)
            continue
        if source == 'srvc':
            continue
        if (source == 'compdata' and text.startswith(_STAT_START)
                and '。' not in text):
            # Part effect strings from the pool (移動力＋１ etc.) are
            # part descriptions, not abilities — they sit right after
            # their part name in pool order.
            cats['items'].append(row)
            continue
        if any(kw in text for kw in SKILL_KW):
            cats['skills'].append(row)
            continue
        if any(kw in text for kw in UI_KW):
            cats['ui'].append(row)
            continue
        if source == 'SLPS':
            if 'データ' in text and 'システム' in text:
                cats['ui'].append(row)
            else:
                cats['skills'].append(row)
            continue
        # compdata remainder: parts and part descriptions vs UI sentences
        if '\n' in text:
            cats['items'].append(row)
        elif (len(text) <= 24 and not _sentence_like(text)
                and text not in ('無し',)):
            cats['items'].append(row)
        else:
            cats['ui'].append(row)
    return cats


def build_index_based_robots_weapons(compdata_path: Path, zkn_entries: list[dict]):
    """Build robot and weapon view data from the REAL index structures.

    Uses compdata_index.py to extract:
      - mech records with their weapon lists (per-mech lists segmented
        from the weapon array by slot index, assigned by anchored
        ordinal alignment — see compdata_index.link_mech_weapons)
      - weapon records (36-byte array; short and long names), each
        attributed to its mech via mech_weapon_records
      - encyclopedia entries (ROBO/CHAR/KYWD with series from PRDC chunk)

    Returns (robots_data, weapons_data, series_list, exclude_names):
      robots_data: [{name, series, pilot, description, weapons, configs}]
      weapons_data: one row per weapon record (short, then long name
        when different): {mech, mechs (all mechs using it), weapon}
      series_list: unique PRDC franchise names, first-appearance order
      exclude_names: weapon + mech names (excluded from pool routing)
    """
    import compdata_index as cdi

    cd = cdi.extract_all(str(compdata_path))
    mech_weapons = cdi.group_mech_weapons(cd['mech_weapons'])
    segments = cdi.segment_weapon_lists(cd['weapons'])
    mech_records = cdi.mech_weapon_records(cd['mechs'], segments)

    # Measured storage budget for mech names: pool slot sizes in COMPDATA.
    slot_by_off = {}
    try:
        import pool as pool_mod
        _rec0 = bytes(banlz.decompress_all(
            compdata_path.read_bytes())[0][1])
        slot_by_off = {s: l for s, _b, l in pool_mod.entries(_rec0)}
    except Exception:
        slot_by_off = {}
    name_limit = {}
    for m in cd['mechs']:
        nm = m.get('name')
        if nm and nm not in name_limit:
            _off = m['name_ptr'] - 0x6D6800
            name_limit[nm] = ((slot_by_off[_off] - 1)
                              if _off in slot_by_off else jp_bytes(nm))

    robo_zkn, series_list, seen_series = {}, [], set()
    for e in zkn_entries:
        s = cdi.zkn_entry_series(e)
        if s and s not in seen_series:
            seen_series.add(s)
            series_list.append(s)
        if e.get('kind') == 'ROBO':
            name = cdi.zkn_entry_name(e)
            if name:
                robo_zkn[name] = e

    robots_data = []
    for mech_name, data in mech_weapons.items():
        zkn_entry = robo_zkn.get(mech_name)
        # Spare-slot placeholder records (予備N) are not glossary
        # robots. Every other mech name stays in the glossary even
        # without an encyclopedia entry or an attributed weapon
        # list (e.g. the Vector units, which have neither).
        if re.fullmatch(r'予備\d+', mech_name):
            continue
        series = cdi.zkn_entry_series(zkn_entry) if zkn_entry else ''
        desc = cdi.zkn_entry_description(zkn_entry) if zkn_entry else ''
        robots_data.append({
            'name': mech_name,
            'series': series,
            'name_limit': name_limit.get(mech_name, jp_bytes(mech_name)),
            'description': desc,
            'weapons': data['weapons'],
            'configs': len(data['configs']),
        })

    # Weapons view attribution: record -> mech (grouped config name),
    # plus the union of mechs using each weapon string.
    rec_mech = {}
    union: dict[str, list[str]] = collections.defaultdict(list)
    for mech, records in mech_records:
        mname = mech.get('name') or ''
        for r in records:
            rec_mech[id(r)] = mname
            for nm in {r['name'], r['name_long']}:
                if mname and mname not in union[nm]:
                    union[nm].append(mname)
    weapons_data = []
    for w in cd['weapons']:
        weapons_data.append({'mech': rec_mech.get(id(w), ''),
                             'mechs': union.get(w['name'], []),
                             'weapon': w['name']})
        if w.get('name_long') and w['name_long'] != w['name']:
            weapons_data.append({'mech': rec_mech.get(id(w), ''),
                                 'mechs': union.get(w['name_long'], []),
                                 'weapon': w['name_long']})
    exclude_names = ({w['name'] for w in cd['weapons']}
                     | {w['name_long'] for w in cd['weapons']}
                     | {m['name'] for m in cd['mechs'] if m.get('name')})
    return robots_data, weapons_data, series_list, exclude_names


def categorize_zkn(entries: list[dict]) -> dict[str, list[dict]]:
    cats: dict[str, list[dict]] = collections.defaultdict(list)
    for entry in entries:
        kind = entry.get('kind', '')
        fields = entry.get('fields', {})
        if kind == 'ROBO':
            cats['robots'].append(entry)
        elif kind == 'CHAR':
            pass  # characters/bios are built by build_characters (00/01 files)
        elif kind == 'KYWD':
            cats['keywords'].append(entry)
    return cats


def view_limit(cats: str, text: str, pool: bool = False) -> str:
    """Per-element limit for view (non-STAGE) surfaces. Measured rules in
    docs/LIMITY_Z.md §2-4; no invented category constants any more.

    battle_quotes: upstream invariant is EXACT byte length vs the JP
    string (srvc_apply.py) -- budget is this element's JP byte length
    minus the 「」 brackets the apply tool adds back.
    everything else: conservative JP-byte-length budget (1 B per PL char),
    which always fits in place; pool repacking adds shared headroom.
    """
    n = jp_bytes(text or "")
    if cats == 'weapons':
        return weapon_name_limit_text(text)
    if cats == 'map_names':
        return map_name_limit_text(text)
    if cats == 'battle_quotes' and not pool:
        return (f'do {max(0, n - 4)} znaków (mniej wolno, więcej nie — '
                f'ten sam rozmiar bajtowy co oryginał JP)')
    return f'do {n} znaków (długość oryginału JP w bajtach)'


def skill_first_limit(first: str, strip: bool,
                      ability_names: set[str], cat: str = 'skills') -> str:
    """Limit for the first piece of a split skill row.

    ``first`` is still the original CP932-decoded text here, before
    ``present()`` normalizes full-width spaces.  Only actual ELF ability names
    receive the flat grid budget; prose fragments retain their byte budget.
    """
    if strip:
        return SPIRIT_STRIP_LIMIT
    if first in ability_names:
        return ABILITY_NAME_LIMIT_TEXT
    return view_limit(cat, first)


def render_view_element(index: int, row: dict, cats: str, seen: dict) -> list[str]:
    label_map = {
        'names_short': 'Imię',
        'bios': 'Opis',
        'battle_quotes': 'Cytat bitewny',
        'robots': 'Robot',
        'weapons': 'Broń',
        'skills': 'Umiejętność',
        'spirits': 'Spirit',
        'items': 'Przedmiot',
        'ui': 'Tekst interfejsu',
        'keywords': 'Termin',
        'synopses': 'Synopsis',
        'map_names': 'Nazwa mapy',
    }
    label = row.get('label') or label_map.get(cats, 'Tekst')
    if cats == 'battle_quotes' and row.get('pool_quote') and not row.get('label'):
        label = 'Cytat (pula gry)'

    lines = [f'{index}. [{label}]']
    if cats == 'spirits' and 'name' in row:
        lines.append(f"   nazwa spirita: {row['name']}")
        text = row['text']
        key = row['name']
    else:
        text = row['text']
        key = text
    if cats == 'battle_quotes' and row.get('srvc_blocks'):
        bl = row['srvc_blocks']
        blabel = 'blok' if len(bl) == 1 else 'bloki'
        lines.append(f'   {blabel}: ' + '、'.join(str(b) for b in bl))
    if cats == 'battle_quotes' and row.get('speakers'):
        lines.append('   mówi: ' + '、'.join(row['speakers']))
    lines.append('   limit: ' + view_limit(cats, text,
                                            pool=bool(row.get('pool_quote'))))
    lines += render_text('   JP: ', text)
    found = tokens(text)
    if found:
        lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))
    repeat = seen.get(key)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[key] = index
    lines.append('   PL:')
    return lines


def render_zkn_element(index: int, entry: dict, cats: str, seen: dict) -> list[str]:
    """Render a ZKN encyclopedia entry."""
    fields = entry.get('fields', {})
    kind = entry.get('kind', '')

    if cats == 'robots':
        name = fields.get('RBTN', '')
        series = fields.get('PRDC', '')
        pilot = fields.get('PLTN', '')
        desc = fields.get('DSCR', '')
        label = f'Robot'
        title = name
        if series:
            title = f'{series} — {name}'
        lines = [f'{index}. [{label}] {title}']
        if pilot:
            lines.append(f'   pilot: {pilot}')
        lines += render_text('   ', desc)
        lines.append('   limit: ' + view_limit(cats, desc))
        lines += token_lines(desc)
        repeat = seen.get(title)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic)')
            return lines
        seen[title] = index
        lines.append('   PL:')
        return lines
    elif cats == 'keywords':
        word = fields.get('WORD', '')
        source = fields.get('SRCE', '')
        desc = fields.get('DSCR', '')
        lines = [f'{index}. [Termin] {word}']
        if source:
            lines.append(f'   źródło: {source}')
        lines += render_text('   ', desc)
        lines.append('   limit: ' + view_limit(cats, desc))
        lines += token_lines(desc)
        repeat = seen.get(word)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic)')
            return lines
        seen[word] = index
        lines.append('   PL:')
        return lines
    elif cats == 'names_short':
        chfn = fields.get('CHFN', '')
        chnn = fields.get('CHNN', '')
        prdc = fields.get('PRDC', '')
        desc = fields.get('DSCR', '')
        lines = [f'{index}. [Imię] {chfn}']
        if chnn and chnn != chfn:
            lines.append(f'   pseudonim: {chnn}')
        if prdc:
            lines.append(f'   seria: {prdc}')
        lines += render_text('   ', desc)
        lines.append('   limit: ' + view_limit(cats, desc))
        lines += token_lines(desc)
        repeat = seen.get(chfn)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic)')
            return lines
        seen[chfn] = index
        lines.append('   PL:')
        return lines
    return []


def _quote_skeleton(s: str) -> str:
    """Consonant skeleton of a quote/weapon name for matching attack
    cries against weapon names: drops small kana, ー, ッ and
    punctuation and collapses repeats, so elongated cries
    (ゲッタァァァビィィィム) match ゲッタービーム."""
    out, prev = [], None
    for ch in s:
        if ch in 'ぁぃぅぇぉァィゥェォーっッゃゅょャュョ ' or \
                ch in '「」『』（）()、。！!?？・…\n\t■□':
            continue
        if ch == prev:
            continue
        out.append(ch)
        prev = ch
    return ''.join(out)


def srvc_speaker_map(rows: list[dict],
                     zkn_all: list[dict]) -> dict[str, list[str]]:
    """Attribute srvc.bin battle quotes to their pilot/mech.

    Each srvc block is one pilot's quote set, and attack cries name
    the speaker's own weapons. Attribution uses EXACT weapon/mech
    name mentions only (no fuzzy skeleton matching), rarity-weighted
    (1/mechs owning the weapon), accumulated over the whole block.
    A pilot is named only when the top mech clears 2.0 with a 2x
    margin, the ZKN encyclopedia gives that mech exactly one pilot,
    and NO other mech with score >= 1.0 has a different known pilot
    (the guard). Otherwise the mech alone is named when it clears
    the same thresholds with no competing mech >= 1.0. Anything else
    is left unattributed — the block number (Q9) stays the certain
    grouping key. The table itself carries no pilot id (Q10 hunt).
    Returns quote text -> ordered distinct speaker strings; texts
    attributed to more than 3 pilots are generic cries and omitted.
    """
    import compdata_index as cdi
    seg_path = D / 'srvc.seg'
    srvc_rows = [r for r in rows
                 if r.get('source') == 'srvc' and '「' in r['text']]
    if not srvc_rows or not seg_path.is_file():
        return {}
    seg_bytes = seg_path.read_bytes()
    seg = [struct.unpack_from('<I', seg_bytes, 4 * k)[0]
           for k in range(len(seg_bytes) // 4)]
    by_block: dict[int, list[str]] = collections.defaultdict(list)
    for r in srvc_rows:
        by_block[bisect.bisect_right(seg, r['off']) - 1].append(r['text'])

    cd = cdi.extract_all(D / 'compdata.bn')
    segments = cdi.segment_weapon_lists(cd['weapons'])
    mwr = cdi.mech_weapon_records(cd['mechs'], segments)
    weapon2mechs: dict[str, set] = collections.defaultdict(set)
    mechname2mechs: dict[str, set] = collections.defaultdict(set)
    for mech, ws in mwr:
        mname = mech['name']
        mechname2mechs[mname].add(mname)
        for w in ws:
            for nm in {w['name'], w.get('name_long') or ''}:
                if nm and len(nm) >= 3:
                    weapon2mechs[nm].add(mname)

    mech2pilot: dict[str, set] = collections.defaultdict(set)
    for e in zkn_all:
        if e.get('kind') != 'ROBO':
            continue
        f = e.get('fields', {})
        rbtn = (f.get('RBTN') or '').strip()
        pltn = (f.get('PLTN') or '').strip()
        if rbtn and pltn and pltn != '－－－':
            mech2pilot[rbtn].add(pltn)

    block_speaker: dict[int, str] = {}
    for bi, texts in by_block.items():
        scores: collections.Counter = collections.Counter()
        for t in texts:
            inner = t.replace('「', '').replace('」', '')
            for wn, ms in weapon2mechs.items():
                if wn in inner:
                    wgt = 1.0 / len(ms)
                    for m in ms:
                        scores[m] += wgt
            for mn, ms in mechname2mechs.items():
                if len(mn) >= 4 and mn in inner:
                    for m in ms:
                        scores[m] += 2.0 / len(ms)
        if not scores:
            continue
        top = scores.most_common(2)
        s1 = top[0][1]
        s2 = top[1][1] if len(top) > 1 else 0.0
        mech = top[0][0]
        if s1 < 2.0 or s1 < 2.0 * max(s2, 0.01):
            continue
        pilots = mech2pilot.get(mech, set())
        if len(pilots) == 1:
            pilot = next(iter(pilots))
            # Guard: no mech with score >= 1.0 may carry a different
            # known pilot — that would break the certain attribution.
            conflict = any(
                sc >= 1.0 and (mps := mech2pilot.get(m, set()))
                and pilot not in mps
                for m, sc in scores.items())
            if not conflict:
                block_speaker[bi] = f'{pilot}（{mech}）'
                continue
        # Mech alone: certain only with no competing mech >= 1.0.
        if all(sc < 1.0 for m, sc in scores.items() if m != mech):
            block_speaker[bi] = mech

    acc: dict[str, list[str]] = collections.defaultdict(list)
    for bi, texts in by_block.items():
        sp = block_speaker.get(bi)
        if not sp:
            continue
        for t in texts:
            if sp not in acc[t]:
                acc[t].append(sp)
    return {t: sps for t, sps in acc.items() if len(sps) <= 3}


def extract_pros_rawt(path: Path) -> list[dict]:
    """Extract every CP932 ``rawt`` field from MTV_PROS.BIN.

    MTV_PROS is a BanLZ container, but its text is not a sequence of NUL
    terminated strings: each text object carries a four-byte length after
    the ``rawt`` tag.  Looking for those objects in the decompressed records
    is what recovers the opening narration (including the record whose text
    is only visible after scrolling).

    The returned rows retain the BanLZ record, VPRO number, field number and
    payload offset.  A malformed length or a non-CP932 payload is an error,
    rather than a reason to silently omit part of the narration.
    """
    raw = path.read_bytes()
    rows: list[dict] = []
    for rec, (_hdr, data) in enumerate(banlz.decompress_all(raw)):
        if data is None:
            continue
        buf = bytes(data)
        vpro = (struct.unpack_from('<I', buf, 36)[0]
                if len(buf) >= 40 and buf[32:36] == b'vpro' else rec + 1)
        cursor = 0
        field_number = 0
        while True:
            at = buf.find(b'rawt', cursor)
            if at < 0:
                break
            if at + 8 > len(buf):
                raise ValueError(f'{path}: truncated rawt header in record {rec}')
            size = struct.unpack_from('<I', buf, at + 4)[0]
            start = at + 8
            end = start + size
            if end > len(buf):
                raise ValueError(
                    f'{path}: rawt length {size} exceeds record {rec}')
            try:
                text = buf[start:end].decode('cp932')
            except UnicodeDecodeError as exc:
                raise ValueError(
                    f'{path}: invalid CP932 rawt in record {rec}, '
                    f'field {field_number + 1}') from exc
            if text.strip():
                field_number += 1
                rows.append({
                    'source': 'proS',
                    'record': rec + 1,  # one-based BanLZ record number
                    'vpro': vpro,
                    'field': field_number,
                    'off': start,
                    'text': text,
                })
            # Skip the complete payload so an ASCII ``rawt`` sequence inside
            # a translated Japanese string cannot be mistaken for a new field.
            cursor = end
    return rows


def _pros_field_complete(text: str) -> bool:
    """Whether a rawt field ends a narrative paragraph.

    In the scrolling records 10 and 11 several text objects continue one
    sentence.  They end in 、/を/で etc.; the following object ends in 。.
    Keeping those objects together avoids giving the translator fragments
    of a sentence instead of a complete narrative element.
    """
    return text.rstrip().endswith(('。', '！', '？'))


def load_pros_narration(path: Path) -> list[dict]:
    """Return all ProS narration, joining only continuation fields.

    Each output row is one translator element.  ``fields`` retains the exact
    source field metadata, so a build can be audited back to every one of the
    original ``rawt`` payloads.
    """
    grouped: list[dict] = []
    current: dict | None = None
    for field in extract_pros_rawt(path):
        if current is None or current['record'] != field['record']:
            current = {
                'source': 'proS',
                'record': field['record'],
                'vpro': field['vpro'],
                'text': '',
                'fields': [],
            }
            grouped.append(current)
        current['text'] += field['text']
        current['fields'].append(field)
        if _pros_field_complete(field['text']):
            current = None

    for row in grouped:
        row['field_numbers'] = [f['field'] for f in row['fields']]
        row['field_count'] = len(row['fields'])
        row['label'] = 'Narracja prologu'
    return grouped


def _pros_source_label(row: dict) -> str:
    numbers = row['field_numbers']
    field_label = (f'pole rawt {numbers[0]}' if len(numbers) == 1
                   else 'pola rawt ' + ', '.join(map(str, numbers)))
    return (f'MtV_ProS.BIN, rekord BanLZ {row["record"]} '
            f'(vpro {row["vpro"]}), {field_label}')


def build_pros_narration_file(rows: list[dict]) -> str:
    """Render the complete ProS opening narration as JP/PL elements."""
    field_total = sum(row['field_count'] for row in rows)
    lines = [
        '# Narracja prologu — SRW Z', '',
        f'{len(rows)} elementów narracji z {field_total} pól `rawt` '
        f'w `{PROS_FILE}`. Wszystkie pola tekstowe są uwzględnione.',
        'Pola kończące się w połowie zdania są połączone z kolejnym polem '
        'tego samego rekordu; kolejność i tekst japoński są zachowane. '
        'Każdy element ma własne pola `JP:` i `PL:`.',
        'Linia `źródło:` jest tylko kontekstem. `limit:` podaje budżet '
        'bajtowy oryginału JP; zapis do tego pliku wymaga osobnego importera '
        'dla MTV_PROS, nie jest to ścieżka scen `stage.bin`.', '',
    ]
    for index, row in enumerate(rows, start=1):
        lines.append(f'{index}. [Narracja prologu]')
        lines.append('   źródło: ' + _pros_source_label(row))
        lines.append('   limit: ' + view_limit('narration', row['text']))
        lines += render_text('   JP: ', row['text'])
        lines += token_lines(row['text'])
        # Do not deduplicate identical prose across different source records:
        # each occurrence is a separate narrative element with its own PL.
        lines.append('   PL:')
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def load_all_view_rows() -> list[dict]:
    sources = {
        'compdata': D / 'compdata.bn',
        'HSFC': D / 'HSFC.BIN',
        'srvc': D / 'srvc.bin',
        'mapname': D / 'mapname.bin',
        'SLPS': D / 'SLPS_258.87',
    }
    all_rows = []
    for source, path in sources.items():
        if not path.is_file():
            continue
        if source == 'SLPS':
            rows = extract_elf_text_rows(path)
        elif source in ('srvc', 'mapname'):
            rows = extract_plain_sjis_rows(path)
        elif source == 'compdata':
            rows = extract_compdata_pool_rows(path)
        else:
            rows = extract_banlz_rows(path)
        for row in rows:
            row['source'] = source
        all_rows.extend(rows)
    return all_rows


def render_robot_element(index: int, robot: dict, seen: dict) -> list[str]:
    """One robot entry (03_roboty.md): name to translate + its series.

    Descriptions live in 01_biosy.md ([Bio robota]), weapon lists with
    attribution in 04_bronie.md. Limit is the measured pool slot size
    of the mech name string in COMPDATA."""
    name = robot['name']
    lines = [f'{index}. [Robot]']
    if robot.get('series'):
        lines.append(f"   seria: {robot['series']}")
    # name_limit holds the JP pool slot (kept for our repack planning); the
    # translator's budget is the screen, see MECH_NAME_LIMIT.
    lines.append('   limit: ' + mech_name_limit_text())
    lines += render_text('   JP: ', name)
    lines += token_lines(name)
    repeat = seen.get(name)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[name] = index
    lines.append('   PL:')
    return lines


def render_series_element(index: int, name: str, seen: dict) -> list[str]:
    """One franchise (series) name from the ZKN PRDC fields."""
    lines = [f'{index}. [Seria]']
    lines.append('   limit: ' + _name_limit_text(name))
    lines += render_text('   JP: ', name)
    lines += token_lines(name)
    repeat = seen.get(name)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[name] = index
    lines.append('   PL:')
    return lines


def render_char_element(index: int, ch: dict, seen: dict) -> list[str]:
    """One character name (00_postacie.md); alias is its own element."""
    name = ch['name']
    lines = [f'{index}. [Postać]']
    if ch['series']:
        lines.append(f"   seria: {ch['series']}")
    lines.append('   limit: ' + _name_limit_text(name))
    lines += render_text('   JP: ', name)
    lines += token_lines(name)
    repeat = seen.get(name)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[name] = index
    lines.append('   PL:')
    return lines


def render_alias_element(index: int, ch: dict, seen: dict) -> list[str]:
    """One character alias/nickname (CHNN), right after its character.

    The same JP alias can belong to different people (サラ, レイ,
    マリア, etc.).  Each ZKN CHAR record carries its own CHNN field, so
    these are NOT shared game strings and must each get an independent PL
    field, even when both alias and owner name match.  Deduplicating by
    alias alone used to turn elements 333/452/642 and six other aliases
    into false "repeats" instead of translatable fields.
    """
    alias = ch['alias']
    lines = [f'{index}. [Alias]']
    lines.append(f"   postać: {ch['name']}")
    if ch.get('series'):
        lines.append(f"   seria: {ch['series']}")
    lines.append('   limit: ' + _name_limit_text(alias))
    lines += render_text('   JP: ', alias)
    lines += token_lines(alias)
    # CHNN belongs to this CHAR record, not to a global alias string:
    # never collapse two people's fields into a "repeat".
    lines.append('   PL:')
    return lines


def render_bio_element(index: int, ch: dict, seen: dict) -> list[str]:
    """One biography (01_biosy.md): character or robot, with series.

    Owner and series are short context lines above `limit:` (read-only
    orientation, explained once at the top of the file); the JP block
    is exactly the biography text to translate."""
    label = 'Bio robota' if ch.get('robot') else 'Bio'
    lines = [f'{index}. [{label}]']
    lines.append(f"   właściciel: {ch['name']}")
    if ch.get('series'):
        lines.append(f"   seria: {ch['series']}")
    lines.append('   limit: ' + view_limit('bios', ch['desc']))
    lines += render_text('   JP: ', ch['desc'])
    lines += token_lines(ch['desc'])
    key = (label, ch['name'])
    repeat = seen.get(key)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[key] = index
    lines.append('   PL:')
    return lines


def render_weapon_element(index: int, weapon_row: dict, seen: dict) -> list[str]:
    """Render a weapon entry with its mech attribution (context line)."""
    weapon = weapon_row['weapon']
    mechs = weapon_row.get('mechs') or (
        [weapon_row['mech']] if weapon_row.get('mech') else [])
    lines = [f'{index}. [Broń]']
    if mechs:
        lines.append('   mechy: ' + '、'.join(mechs))
    lines.append('   limit: ' + view_limit('weapons', weapon))
    lines += render_text('   JP: ', weapon)
    lines += token_lines(weapon)
    repeat = seen.get(weapon)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[weapon] = index
    lines.append('   PL:')
    return lines


def build_view_files(rows: list[dict], zkn_all: list[dict],
                     spirits: list[dict], spirit_descs: list[dict],
                     speakers: list[str],
                     ability_names: set[str] | None = None) -> dict[str, str]:
    if ability_names is None:
        ability_names = {
            s['name'] for s in spirits
            if s.get('kind') == 'ability' or
            (s.get('kind') is None and s['name'] not in SPIRIT_COMMAND_NAMES)
        }

    # Robots/weapons first: their name sets exclude pool duplicates below.
    robots_data, weapons_data, series_list, exclude_names = \
        build_index_based_robots_weapons(D / 'compdata.bn', zkn_all)
    characters = build_characters(zkn_all, speakers)

    by_source = collections.defaultdict(list)
    for row in rows:
        by_source[row['source']].append(row)

    all_cats = collections.defaultdict(list)
    for source, src_rows in by_source.items():
        c = categorize_view_rows(src_rows, source, exclude_names)
        for cat, cat_rows in c.items():
            all_cats[cat].extend(cat_rows)

    # ZKN keyword entries (encyclopedia terms)
    for cat, entries in categorize_zkn(zkn_all).items():
        all_cats[cat].extend(entries)

    # Spirits
    all_cats['spirits'] = spirits
    all_cats['skills'].extend(spirit_descs)

    # Battle-quote speakers (srvc blocks -> pilot/machine), Q6.
    speaker_map = srvc_speaker_map(rows, zkn_all)

    files: dict[str, str] = {}
    for filename, title, cat in VIEW_FILES:
        if cat == 'characters':
            n_alias = sum(1 for c in characters if c['alias'])
            lines = [f'# {title} — SRW Z', '',
                     f'{len(characters)} postaci z encyklopedii gry '
                     f'(MtVZknPt) i mówców scen fabularnych. Każda postać '
                     f'ma element z imieniem do przetłumaczenia; aliasy '
                     f'mają własne elementy zaraz po postaci '
                     f'({n_alias} aliasów). Biosy postaci: '
                     f'01_biosy.md. Imiona i aliasy to słownik pisowni: '
                     f'wpisuj pełne polskie nazwy — pola JP w encyklopedii '
                     f'gry są krótkie (dokładnie tyle bajtów, ile ma '
                     f'japońskie imię), więc sztywny limit bajtowy '
                     f'uciąłby polskie imię i nazwisko. Dłuższe polskie '
                     f'nazwy będzie trzeba przepakować w encyklopedii '
                     f'gry przy zapisie; tutaj liczy się jedna spójna '
                     f'pisownia w całym pakiecie. Aliasy różnych osób są '
                     f'zawsze osobnymi polami PL, nawet gdy mają '
                     f'identyczny tekst JP (np. サラ, レイ) — każdy '
                     f'odpowiada własnemu polu CHNN w osobnym rekordzie '
                     f'CHAR encyklopedii.',
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen: dict = {}
            index = 0
            for ch in characters:
                index += 1
                lines += render_char_element(index, ch, seen)
                lines.append('')
                if ch['alias']:
                    index += 1
                    lines += render_alias_element(index, ch, seen)
                    lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'bios':
            bios = [c for c in characters if c['desc']]
            robot_bios = [{'name': r['name'], 'series': r['series'],
                           'robot': True,
                           'desc': _clean_desc(r['description'])}
                          for r in robots_data if r.get('description')]
            lines = [f'# {title} — SRW Z', '',
                     f'{len(bios)} biosów postaci i {len(robot_bios)} '
                     f'biosów robotów z encyklopedii gry. Każdy bio ma '
                     f'w linii `właściciel:` (nad `limit:`) oraz '
                     f'serię pochodzenia. Nazwy postaci są w 00_postacie.md, '
                     f'a nazwy robotów (z serią) w 03_roboty.md.',
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen = {}
            index = 0
            for ch in bios + robot_bios:
                index += 1
                lines += render_bio_element(index, ch, seen)
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'battle_quotes':
            cat_rows = all_cats.get(cat, [])
            uniq_map: dict[str, dict] = {}
            for r in cat_rows:
                uniq_map.setdefault(r['text'], r)
            uniq = list(uniq_map.values())
            for r in uniq:
                r['speakers'] = speaker_map.get(r['text'], [])
            # Certain grouping key (Q9): srvc.bin block numbers per
            # quote text. One block = one in-game voice set; the
            # mówI: line is only a weapon-based guess at the mech.
            seg_path = D / 'srvc.seg'
            if seg_path.is_file():
                seg_bytes = seg_path.read_bytes()
                seg_offs = [struct.unpack_from('<I', seg_bytes, 4 * k)[0]
                            for k in range(len(seg_bytes) // 4)]
                text_blocks: dict[str, set] = collections.defaultdict(set)
                for r in cat_rows:
                    if r.get('source') == 'srvc' and 'off' in r:
                        bi = bisect.bisect_right(seg_offs, r['off']) - 1
                        if bi >= 0:
                            text_blocks[r['text']].add(bi)
                for r in uniq:
                    bl = sorted(text_blocks.get(r['text'], ()))
                    if bl:
                        r['srvc_blocks'] = bl
            pool_n = sum(1 for r in uniq if r.get('pool_quote'))
            lines = [f'# {title} — SRW Z', '',
                     f'{len(uniq)} unikalnych cytatów bitewnych '
                     f'z {len(cat_rows)} wystąpień w plikach gry '
                     f'(srvc.bin oraz pula COMPDATA; w tym {pool_n} '
                     f'cytatów tylko z puli). Każdy cytat jest tu tylko '
                     f'raz — powtarzające się wystąpienia w grze '
                     f'dziedziczą to tłumaczenie.',
                     'Limity cytatów z srvc.bin są dokładne co do bajta; '
                     'cytaty z puli COMPDATA mają limit długości oryginału JP. '
                     'Przy cytatach z srvc.bin linia `blok:` (lub `bloki:`) '
                     'podaje numer bloku w pliku srvc.bin — to pewny klucz: '
                     'jeden blok to jeden zestaw cytatów jednego głosu w '
                     'grze, więc cytaty z tego samego bloku mają tego '
                     'samego mówcę. Linia `mówi:` (gdy jest) podaje '
                     'PEWNEGO pilota (lub pewną maszynę), wynikającego z '
                     'dokładnych nazw broni wymienionych w całym bloku i '
                     'encyklopedii ZKN; gdy jej nie ma, mówca nie wynika '
                     'pewnie z danych (nie zgadujemy) — ustal go z całego '
                     'bloku po numerze `blok:`. Cytaty bez `blok:` to '
                     'cytaty z puli COMPDATA; teksty z kilku bloków to '
                     'wspólne okrzyki wielu pilotów. ',
                     QUOTES_HEADER_NOTE,
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`.', '']
            seen = {}
            for index, row in enumerate(uniq, start=1):
                lines += render_view_element(index, row, cat, seen)
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'robots':
            # Series (franchise) names first, then the mechs themselves.
            lines = [f'# {title} — SRW Z', '',
                     f'{len(series_list)} serii (franczyz) oraz '
                     f'{len(robots_data)} robotów. Tutaj tłumaczysz tylko '
                     f'nazwy: serie (na górze) i nazwy robotów z serią '
                     f'pochodzenia. Nazwy serii to słownik pisowni — '
                     f'pełna polska nazwa, bez sztywnego limitu bajtowego '
                     f'JP (patrz 00_postacie.md). Opisy robotów są '
                     f'w 01_biosy.md ([Bio robota]), a bronie '
                     f'z przypisaniem do mechów w 04_bronie.md.',
                     ROBOTS_HEADER_NOTE,
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            index = 0
            seen_s: dict = {}
            for sname in series_list:
                index += 1
                lines += render_series_element(index, sname, seen_s)
                lines.append('')
            lines.append('## Roboty')
            lines.append('')
            seen = {}
            for robot in robots_data:
                index += 1
                lines += render_robot_element(index, robot, seen)
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'weapons':
            # Index-based weapon data, in game record order (records are
            # grouped by mech list), each attributed to its mech(s).
            lines = [f'# {title} — SRW Z', '',
                     f'{len(weapons_data)} pozycji broni z danych gry '
                     f'(kolejność jak w pliku gry — rekordy są pogrupowane '
                     f'listami mechów; najpierw nazwa krótka, potem długa, '
                     f'gdy rekord broni ma dwie nazwy; powtarzające się '
                     f'nazwy mają oznaczenie powtórzenia i dziedziczą '
                     f'tłumaczenie).',
                     'Każda pozycja pokazuje w linii `mechy:` (nad `limit:`), '
                     'z jakiego mecha pochodzi; gdy ta sama nazwa występuje '
                     'u kilku mechów, linia wymienia wszystkie.',
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen = {}
            for index, wrow in enumerate(weapons_data, start=1):
                lines += render_weapon_element(index, wrow, seen)
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'skills':
            # Keep the original rows here.  The final spirit merge retires
            # descriptions which are already represented in 06_spirity.md;
            # dropping them at render time would change existing element
            # numbers and leave the package without its audit trail.
            #
            # A multi-line entry is split only when its first line has the
            # shape of a name.  Spirit-band strings are split too, but their
            # pieces must say "leave empty" instead of receiving a name or
            # prose budget.
            lines = [f'# {title} — SRW Z', '',
                     f'{len(all_cats.get(cat, []))} wpisów. Nazwa '
                     f'i opis umiejętności to osobne elementy z własnymi '
                     f'limitami — nie mieszaj ich.',
                     SKILLS_HEADER_NOTE,
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen = {}
            index = 0
            for row in all_cats.get(cat, []):
                text = row['text']
                first, _, rest = text.partition('\n')
                _no_split_end = (
                    first[-1:] in 'がにをのにはへとでやも'
                    or first.endswith(('から', 'まで', 'より', 'する',
                                       'される', 'なる', 'ます', 'です')))
                strip = is_spirit_strip(text)
                if (rest and len(first) <= 30
                        and '。' not in first
                        and not _sentence_like(first)
                        and not _desc_like(first)
                        and not _no_split_end):
                    index += 1
                    # Only a real ability name gets the flat grid budget.
                    # A sentence fragment keeps the CP932 byte budget of the
                    # original first line, before present() normalizes spaces.
                    first_limit = skill_first_limit(
                        first, strip, ability_names, cat)
                    lines += _piece_lines(
                        index, 'Umiejętność', first, first_limit, seen)
                    lines.append('')
                    index += 1
                    lines += _piece_lines(
                        index, 'Opis umiejętności', rest,
                        SPIRIT_STRIP_LIMIT if is_spirit_strip(rest)
                        else view_limit(cat, rest), seen,
                        context=f'umiejętność: {first}')
                    lines.append('')
                else:
                    # Unsplit entries are effect labels or wrapped sentences,
                    # not names: only names get the measured screen budget.
                    index += 1
                    lines += _piece_lines(
                        index, 'Umiejętność', text,
                        SPIRIT_STRIP_LIMIT if strip else view_limit(cat, text),
                        seen)
                    lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'spirits':
            # Spirit name and its description are separate elements,
            # each with its own limit (the name limit is the tight one).
            lines = [f'# {title} — SRW Z', '',
                     f'{len(all_cats.get(cat, []))} spiritów. Każdy spirit '
                     f'ma dwa elementy: nazwę i opis — z osobnymi limitami.',
                     SPIRITS_HEADER_NOTE,
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen = {}
            index = 0
            for sp in all_cats.get(cat, []):
                index += 1
                lines += _piece_lines(
                    index, 'Spirit', sp['name'],
                    spirit_name_limit_text(sp['name'], sp.get('kind')), seen)
                lines.append('')
                index += 1
                lines += _piece_lines(index, 'Opis spirita', sp['text'],
                                      view_limit(cat, sp['text']), seen,
                                      context=f"spirit: {sp['name']}")
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'items':
            # Pool parts come as name/description pairs in pool order.
            # Names are their own elements; descriptions (stat-effect
            # lines or sentences) are [Opis części] with the part named
            # in kontekst.
            lines = [f'# {title} — SRW Z', '',
                     f'{len(all_cats.get(cat, []))} wpisów. Nazwa części '
                     f'i jej opis to osobne elementy z własnymi limitami.',
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen = {}
            index = 0
            last_name = ''
            for row in all_cats.get(cat, []):
                text = row['text']
                first, _, rest = text.partition('\n')
                if rest and len(first) <= 24 and not _desc_like(first):
                    index += 1
                    lines += _piece_lines(index, 'Przedmiot', first,
                                          item_name_limit_text(first), seen)
                    lines.append('')
                    last_name = first
                    index += 1
                    lines += _piece_lines(index, 'Opis części', rest,
                                          view_limit(cat, rest), seen,
                                          context=f'część: {first}')
                    lines.append('')
                elif _desc_like(text):
                    index += 1
                    ctx = f'część: {last_name}' if last_name else None
                    lines += _piece_lines(index, 'Opis części', text,
                                          view_limit(cat, text), seen,
                                          context=ctx)
                    lines.append('')
                else:
                    index += 1
                    lines += _piece_lines(index, 'Przedmiot', text,
                                          item_name_limit_text(text), seen)
                    lines.append('')
                    last_name = text
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'keywords':
            # Term, its source series and its definition: three separate
            # translatable pieces, each with its own limit.
            lines = [f'# {title} — SRW Z', '',
                     f'{len(all_cats.get(cat, []))} terminów. Każdy termin '
                     f'ma osobne elementy: nazwę terminu, źródło (serię) '
                     f'i definicję — z osobnymi limitami.',
                     'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen = {}
            index = 0
            for e in all_cats.get(cat, []):
                f = e.get('fields', {})
                word = (f.get('WORD') or '').strip()
                srce = (f.get('SRCE') or '').strip()
                desc = _clean_desc(f.get('DSCR') or '')
                if word:
                    index += 1
                    lines += _piece_lines(index, 'Termin', word,
                                          view_limit(cat, word), seen)
                    lines.append('')
                if srce:
                    index += 1
                    lines += _piece_lines(index, 'Źródło', srce,
                                          view_limit(cat, srce), seen,
                                          context=f'termin: {word}')
                    lines.append('')
                if desc:
                    index += 1
                    lines += _piece_lines(index, 'Definicja', desc,
                                          view_limit(cat, desc), seen,
                                          context=f'termin: {word}')
                    lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        cat_rows = all_cats.get(cat, [])
        if not cat_rows:
            continue
        lines = [f'# {title} — SRW Z', '',
                 f'{len(cat_rows)} elementów. Kolejność jest kolejnością gry.',
                 'Format elementu: linie nad `limit:` (np. `seria:`, `właściciel:`, `mechy:`, `część:`) to tylko kontekst do czytania — nie tłumaczysz ich. `JP:` to tekst do przetłumaczenia, polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści pole '
                 'w grze.', '']
        seen: dict = {}
        is_zkn = False
        for index, row in enumerate(cat_rows, start=1):
            if is_zkn and isinstance(row, dict) and 'fields' in row:
                lines += render_zkn_element(index, row, cat, seen)
            else:
                if isinstance(row, dict) and 'text' in row:
                    lines += render_view_element(index, row, cat, seen)
            lines.append('')
        files[filename] = '\n'.join(lines).rstrip() + '\n'
    return files


def count_slots(files: dict[str, str]) -> tuple[int, int]:
    elements = slots = 0
    for text in files.values():
        elements += len(re.findall(r'^\d+\. \[', text, re.M))
        slots += len(re.findall(r'^   PL:$', text, re.M))
    return elements, slots


def build_readme(scene_total: int, scene_lines: int, view_rows: int,
                 scene_slots: int, view_slots: int,
                 battle_quotes: int, map_names: int,
                 robots: int, chars: int, keywords: int,
                 spirits: int) -> str:
    return f"""# SRW Z — pakiet dla tłumacza (japoński → polski), wersja {VERSION}

To jest cały tekst fabularny i cały tekst nazw tej gry, w jednej paczce w formacie
identycznym z pakietem do SRW Y i SRW OE. Tłumaczy się **tekst w plikach `.md`**,
wpisując polski po znaczniku `PL:`. Nie trzeba znać JSON-ów ani żadnych narzędzi.

## 0. W skrócie

1. Rozpakowujesz **`sceny.zip`** — fabuła: **{scene_total} scen**, **{scene_lines} linii**
   dialogu i narracji, w kolejności rozgrywki (chronologii gry —
   legenda tras w `spis-scen.md`). Do wpisania: **{scene_slots} linii `PL:`**.
2. Rozpakowujesz **`widoki.zip`** — narracja prologu z `MtV_ProS.BIN`,
   nazwy, biosy, cytaty bitewne, roboty, bronie, umiejętności, spirity,
   przedmioty, interfejs, encyklopedia, synopsy, nazwy map.
   Do wpisania: **{view_slots} linii `PL:`** (razem w całym pakiecie
   **{scene_slots + view_slots}**). Wszystkie pola narracji prologu są w
   `00_narracje_prologu.md`, z polami `JP:` i `PL:`.
3. Każdy element ma tę samą budowę: krótkie linie kontekstu nad `limit:`
   (tylko do czytania), potem `JP:` (tekst do przetłumaczenia) i `PL:`
   (**polski wpisujesz po `PL:`**).
4. Odsyłasz pliki **tak jak są** (może być zip). Nie zmieniasz nazw plików, numerów
   ani linii japońskich.

## 1. Jak wygląda jeden element

```text
14. [Dialog]
   mówi: ヘンケン
   limit: do 61 znaków
   JP: 「ん…？」
   PL:
```

Liczba przy `limit:` jest **inna dla każdego elementu** — to zmierzony budżet
miejsca tego konkretnego tekstu w grze (pkt 3). Przykład wyżej jest ilustracyjny.

- Linie nad `limit:` (`mówi:`, `blok:`, `seria:`, `właściciel:`, `mechy:`, `część:`
  itd.) — **tylko do czytania, nie tłumacz**: mówią, kogo lub czego dotyczy
  element. Na górze każdego pliku jest o tym jedna uwaga — celowo nie
  powtarzamy jej przy każdym elemencie. Nazwisk mówców w scenach nie
  tłumaczysz; ich pisownię ustalasz raz w `00_postacie.md`.
- `JP:` — **dokładnie ten tekst tłumaczysz**, nic więcej i nic z linii
  kontekstowych. Jeśli tekst ma kilka linii, kolejne linie są **wcięte
  trzema spacjami** pod `JP:`.
- Nawiasów `「」` / `（…）` po `PL:` **nie wpisuj** — dopisuje je narzędzie
  przy zapisie (limit przy kwestii już uwzględnia je w koszcie). Jeśli je
  mimo to wpiszesz, narzędzie zdejmie je i dopisze raz — nic się nie podwoi.
  **Wyjątek: menu wyboru** — tam zachowujesz trzy pary `「」` (zasada 3
  w pkt 2).
- `limit:` — ile polskich znaków mieści się w grze (patrz punkt 3). Jedna liczba.
- `tokeny:` — kody gry, które zostają nietknięte (m.in. znaczniki ikon
  w postaci `<>` z liczbą, np. `<28>`).
- `PL:` — tu wpisujesz polski, w tej samej linii co znacznik. **Puste `PL:`
  znaczy „bez zmian”** — tekst japoński zostaje w grze i nic nie jest
  zapisywane. Tak zostawiasz elementy, których nie tłumaczymy (np. ciągi
  ikon, znaki testowe, układ kana).
- Nawiasy pełnoszerokie `＜…＞` w `JP:` **są widocznym tekstem** — to nie ikona
  ani znacznik gry. Tłumaczysz tekst w środku, a oba nawiasy `＜` `＞`
  zostawiasz (narzędzie sprawdza, że jest ich tyle samo co w japońskim).
  Przykład: `JP: ＜設定画面へ＞` → `PL: ＜Do ekranu ustawień＞`. Znacznikiem
  ikony jest **wyłącznie** ASCII `<>` z liczbą (`<28>`, `<-5>`) — tego nie ruszasz.

## 2. Zasady

1. **Piszesz tylko po `PL:`.** Blok `JP:` nad `PL:` jest nienaruszalny — po nim
   narzędzia znajdują miejsce w grze.
2. **Nie zmieniasz numerów ani kolejności elementów** (`1.`, `2.`, `3.`).
3. **Cały tekst jednej kwestii wpisujesz w jednej linii po `PL:`** — nie łamiesz linii
   i nie liczysz, gdzie wypada przejście do następnej. Łamaniem i wcięciami zajmują się
   narzędzia. Liczysz tylko znaki: `limit:` podaje, ile ich wolno.
   **Wyjątek — menu wyboru:** jeśli `JP:` ma kilka linii, a każda jest w `「」`
   (np. `「…選択」` + `「１．…」` + `「２．…」`), wpisz po `PL:` **wszystkie
   pary `「」` w tej samej kolejności i w jednej linii**, np.:
   `PL: 「Wybór Denzila」「1. Ucieczka z kolonii」「2. Odzyskanie Gundamów」`.
   Importer rozdzieli pary z powrotem na osobne linie — opcje nie mogą się
   zlać ani zostać rozcięte. Limit takiego elementu mówi, że każda linia ma
   mieć najwyżej 34 kolumny (pary `「」` też się w niej mieszczą).
   **Wyjątek — pliki `widoki`:** tam, gdzie ekran gry nie zawija tekstu sam (np. opisy
   umiejętności w ekranie Database), łamiesz linie **tak samo jak w japońskim**:
   tyle samo linii, a przejście w tym samym miejscu zdania.
4. **Nie tłumaczysz tokenów gry** — zostają dokładnie takie, jakie są: `$n`, `$c`,
   `$F`, `$l`, `％`, `＃`, `{{0}}`, `《…》`. Wiersz `tokeny: zachowaj dokładnie: [...]`
   pod elementem wylicza je wszystkie. `$n`/`$f` to imię bohatera wpisywane
   przez grę (7 kolumn po rozwinięciu), `$F` — pełne imię i nazwisko (14 kolumn),
   `$l` — 6 kolumn, a `$c` to **nazwa drużyny wpisana przez gracza** (długość
   nieograniczona — przy `$c` zostaw w tekście wyraźny zapas).
5. **Jedna nazwa — jedna pisownia** w całym pakiecie. Imiona i nazwy ustalasz w plikach
   `00_postacie.md` i tam ich potem używasz w dialogach.
6. Tekst japoński pokazujemy **bez znaków, których nie widać**: bez wcięć, bez pustych
   linii, bez znaczników formatowania. To, jak tekst jest ustawiony na ekranie,
   odtwarzają narzędzia — Ty piszesz sam tekst. (Nawiasy `「」` i `（…）`
   dopisuje narzędzie — nie wpisuj ich po `PL:`; wyjątek to menu wyboru
   z zasady 3.)

7. **Powtórzenie tylko przy tym samym mówcy.** Jeśli `JP:` jest identyczne,
   ale linia `mówi:` wskazuje inną osobę, każdy element ma własne `PL:` —
   nawet gdy japoński napis jest taki sam. Nie dziedzicz tłumaczenia po
   samym JP: np. `「ワン！」` może być szczekaniem psa u jednego mówcy
   i „One!” Kappeia u drugiego.

8. **Nazwy mają jedną, zmierzoną liczbę znaków — przeczytaj ją z `limit:`.**
   Liczba jest **taka sama dla całej grupy** i nie zależy od długości nazwy
   japońskiej:
   - **komendy ducha** (愛, 集中, 熱血, ひらめき…) — **7 znaków** (kolumna
     z kosztem SP, 91 px),
   - **umiejętności pilota** (底力, 援護攻撃, カウンター…) — **10 znaków**
     (siatka wyszukiwania umiejętności),
   - **nazwy robotów** — **23 znaki** (pełna nazwa; zapis przepakujemy po
     naszej stronie, patrz `03_roboty.md`),
   - **nazwy broni** — **20 znaków** (`04_bronie.md`; pełna nazwa, nie skrót),
   - **nazwy części** — **12 znaków** (`07_przedmioty.md`; wąski wiersz listy),
   - **nazwy map** — **24 znaki** (`11_nazwy_map.md`; własny rekord 256 B).

   Gdy japońska nazwa jest **szersza** niż ta liczba, w `limit:` stoi jej
   własna długość w bajtach (zawsze większa) — wtedy trzymaj się tej liczby.

   W linii `limit:` podajemy też, o które pole chodzi, np.
   `do 7 znaków (komenda ducha — kolumna z kosztem SP)`. **Nie licz nic
   sam** — jeśli `limit:` mówi 7, wpisujesz najwyżej 7 znaków.

## 3. Limity

`limit:` podaje **liczbę polskich znaków, jaka mieści się w grze w miejscu tego
tekstu**. Limity są zmierzone na plikach gry (dokumentacja projektu
`docs/LIMITY_Z.md`); nie ma jednej liczby dla wszystkich kwestii.

- **Dialogi i narracja (`sceny.zip`):** okno gry to **3 linie × 34 kolumny**.
  Limit przy kwestii to wyłącznie budżet wyświetlania: ile polskich znaków
  mieści okno po odjęciu nawiasów (dopisywanych przez narzędzie)
  i rozwinięć tokenów (`$n` zajmuje 7 kolumn,
  `$F` 14, choć widać 2 znaki) — typowo **98 znaków**, mniej przy tokenach.
  Długość tekstu **nie jest** ograniczona długością japońskiego oryginału:
  jeśli polska kwestia jest dłuższa niż miejsce po oryginale w pliku gry,
  narzędzie zapisujące dopisuje ją na koniec rekordu sceny i przepisuje
  wskaźniki (relokacja), więc ogranicza Cię tylko okno ekranu. Jeśli Twój
  tekst nie mieści się w oknie (po zawinięciu wychodzi więcej niż 3 linie),
  **skróć sensownie** — narzędzie odrzuci taki tekst przed zapisem
  i powie dlaczego. **Menu wyboru** (kilka linii `JP:`, każda w `「」`) ma
  limit specjalny: trzy pary `「」` po `PL:`, każda para = jedna linia
  w grze; wiążący jest limit 34 kolumn na linię, nie łączne 98 znaków.
- **Cytaty bitewne (`02_cytaty_bitewne.md`):** gra pobiera je po przesunięciach
  bajtowych, więc polski tekst musi mieć **dokładnie tyle bajtów co oryginał
  japoński** (mniej wolno — dopełniamy, więcej nie wolno). Limit przy cytacie
  to jego własny budżet; zwykle to kilkanaście–kilkadziesiąt znaków.
  (Cytaty tylko z puli COMPDATA mają limit długości oryginału JP.)
  **Podział linii:** `\\n` wpisujesz jak w japońskim — to wymuszony koniec
  linii i **1 znak z limitu**. Łam na granicy słów tak, żeby linia nie
  przekroczyła **42 znaków** (tyle ma najszersza linia rysowana przez samą
  grę), a liczba linii była jak w oryginale: 1, 2 albo najwyżej 3. Polski
  znak = 1 kolumna (czcionka 12 px), więc mieści się ich dokładnie tyle, ile
  kolumn ma pole; cały budżet z `limit:` obejmuje wszystkie linie razem.
- **Nazwy, opisy, UI, roboty, bronie, synopsy, mapy (`widoki.zip`):** limit to
  albo **zmierzone pole na ekranie** (nazwy), albo długość oryginału
  japońskiego w bajtach (polski znak = 1 bajt). Trzymanie się liczby zawsze
  się mieści; gdy polski tekst jest dłuższy niż jego miejsce w pliku gry,
  przepakowanie/relokację robimy po swojej stronie — nie przekraczaj limitu
  bez konsultacji.
- **Zmienione pola na ekranie** (pomiary z tej samej wersji gry, opis
  i źródła: `docs/LIMITY_Z.md` §23). Polski znak = 1 kolumna, bo czcionka
  projektu jest w połowie szerokości (12 px):

  | pole | pojemność | czego dotyczy |
  |---|---|---|
  | kolumna komend ducha (koszt SP rysowany przy 91 px) | **7 znaków** | komendy ducha w `06_spirity.md` |
  | siatka wyszukiwania umiejętności (cztery kolumny) | **10 znaków** | umiejętności pilota w `06` i nazwy w `05` |
  | kolumna umiejętności w okienku awansu (147 px) | 12 znaków | — |
  | panel pomocy / opisy w `05`, `07`, `08`, `09` | **42 znaki w linii**, maks. 4 linie | opisy |
  | komórka paska spiritów (jedna na spirita) | **2 znaki** | ciągi paska spiritów (zostaw puste) |
  | nazwa robota (`03_roboty.md`) | **do 23 znaków** (pełna nazwa; slot JP już nie ogranicza — pulę COMPDATA przepakowujemy) |
  | nazwa broni (`04_bronie.md`) | **do 20 znaków** (pełna nazwa; kolumna broni mieści 16 znaków JP pełnej szerokości, panel szczegółów 32) |
  | nazwa części (`07_przedmioty.md`) | **do 12 znaków** (wąski wiersz listy części; dłuższy oryginał JP ma własny budżet) |
  | nazwa mapy (`11_nazwy_map.md`) | **do 24 znaków** (rekord 256 B w `MAP/MAPNAME.BIN` — miejsca jest dużo) |

  Wartości w tabeli to **maksimum, nie sugestia**: 10–14 znaków w komendzie
  ducha się nie zmieści (kolumna ma 7), a w nazwie umiejętności zmieści się
  najwyżej 10. Nazwy robotów, broni i części mają własne liczby, bo ich zapis przepakowujemy
  (§24 w `LIMITY_Z.md`). Dłuższe opisy w `05`/`08` łamiesz na tyle samo
  linii co japoński, pilnując 42 znaków w linii.
- Tokeny `$n`, `$F`, `$c` itd. liczą się z **rozwiniętą** szerokością, nie
  z liczbą znaków. Przy `$c` (nazwa drużyny gracza) zostaw dodatkowy zapas.
- **Imiona postaci, aliasy i serie (`00_postacie.md`, góra
  `03_roboty.md`):** to słownik pisowni — wpisuj pełne polskie nazwy
  (imię i nazwisko), bez sztywnego limitu bajtowego. Pola JP tych nazw
  w encyklopedii gry są dokładne co do bajta (np. imię 兜甲児 to tylko
  6 bajtów), więc polska pisownia często się w nie nie mieści; dłuższe
  nazwy będzie trzeba przepakować w encyklopedii przy zapisie
  (osobny krok po stronie narzędzi).

## 4. Polskie znaki

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` są przygotowane w polskiej czcionce
projektu (glify w ELF gry, kodowanie jednym bajtem na znak w dialogach).
**Czcionka została potwierdzona przez właściciela w PCSX2 28 grudnia 2026**
(kit v5): pangram wyświetlił się na trasie Rand, wszystkie 18 polskich liter
działało, a przycinanie Ó/Ą zostało naprawione. Potwierdzona jest ścieżka
dialogowa; ścieżka menu/bold nie została osobno zrzutowana. To nie jest
potwierdzenie całego przetłumaczonego ISO ani każdego pola tekstowego. Jeśli
po patchu zobaczysz krzaczki albo brak znaków, zgłoś to ze screenami zamiast
zgadywać. Poza polskimi literami nie używaj znaków spoza zwykłego ASCII i
japońskiej interpunkcji. Zamiast myślnika `—` pisz `-`. Nawiasy `「」` i `（）`
dopisuje narzędzie — nie wpisuj ich po `PL:`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabuła w kolejności rozgrywki: prologi Setsuko i Rand, wspólna fabuła, rozgałęzienia (Pacyfik/Gallia, ścieżki A/B, ZEUTH/ZAFT) |
| `widoki.zip` | 13 plików: narracja prologu z `MtV_ProS.BIN`, postacie, biosy, cytaty, roboty, bronie, umiejętności, spirity, przedmioty, interfejs, encyklopedia, synopsy, nazwy map |
| `spis-scen.md` | Spis wszystkich scen (w `sceny.zip`) |

## 6. Mechanizm patchowania

Po wypełnieniu wszystkich `PL:` zwróć pliki MD z `sceny.zip` **i** z `widoki.zip`.

**a) Dialogi (`stage.bin`) — importer i testowana ścieżka dialogowa**

    python3 tools/apply_pl_translation.py --md-dir <folder_z_md> --iso <moje.iso>

Narzędzie zawija polski tekst do okna 3×34, koduje polskie litery na bajty
dialogowe, dokłada nawiasy i zapisuje kwestie do gry. Kwestie dłuższe niż
miejsce po japońskim oryginale dopisuje na koniec rekordu sceny
z przepisaniem wskaźników (relokacja), więc nie musisz skracać tekstu do
długości oryginału — liczy się tylko okno ekranu (pkt 3). Przed zapisem
odrzuca wyłącznie teksty, które nie mieszczą się w oknie (raport podpowie,
które i dlaczego); na końcu weryfikuje strukturę wskaźników.

**b) Widoki (nazwy/opisy/UI/cytaty) — importer częściowy**

Nie ma jeszcze jednego narzędzia MD→gra dla wszystkich widoków (pula COMPDATA,
ELF, SRVC, ZKN i MAPNAME mają osobne mechanizmy i własne limity z pkt 3).
Istnieje już importer nazw robotów `tools/apply_pl_robots.py`, który przepakowuje
pulę COMPDATA i sprawdza odczyt; pozostałe powierzchnie widoków wymagają osobnych
ścieżek zapisu. Wypełnione pliki `widoki` przechowujemy i wgramy etapami — nie
zakładaj, że cały pakiet widoków jest już obsługiwany. Limity w widokach są
konserwatywne (zapas po stronie oryginału JP), a pełne wgrywanie wymaga osobnej
walidacji.

**c) Samodzielny bat**

W katalogu `kit/` jest `PATCH_PL.bat` — kopiuje Twoje ISO do nowej kopii
(oryginał zostaje nietknięty), pyta o folder z plikami MD i o ISO, a potem
przeprowadza kroki z pkt a) na kopii. Patch polskiej czcionki (ELF) jest
osobnym krokiem `PATCH_TEST.bat` (polska czcionka potwierdzona w teście
PCSX2 właściciela).

## 7. Pliki źródłowe

- `stage.bin` — scenariusz główny (204 sceny fabuły + rekord systemowy; kolejność w pakiecie wg wykresu scenariusza z `compdata.bn`)
- `srvc.bin` — dialog bitwy (cytaty bitewne)
- `compdata.bn` — nazwy, biosy, teksty interfejsu, opisy jednostek i broni
- `HSFC.BIN` — synopsy etapów
- `mapname.bin` — nazwy map
- `SLPS_258.87` — boot ELF: umiejętności, spirity, teksty UI
- `MtVZknKW.bin` / `MtVZknPt.bin` / `MtVZknRt.bin` — encyklopedia (zukan)
- `MtV_ProS.BIN` — wszystkie pola `rawt` narracji prologu; pełny tekst jest
  w `widoki.zip/00_narracje_prologu.md` (pola `JP:` i `PL:`)

## 8. Wersja

Poniższa lista jest historią wersji; każdy wpis opisuje stan w momencie
odpowiedniej wersji, a nie aktualne ograniczenia. Aktualny stan i pomiary:
`docs/LIMITY_Z.md` (pomiar: §29; synchronizacja README: §30).

Wersja {VERSION}: pełny pakiet z wszystkimi tekstami z plików gry; limity
per element zmierzone na plikach gry (koniec z jedną liczbą 270 dla wszystkiego).
Uwagi do tej wersji: pakiet zawiera wyłącznie tekst japoński i miejsce na
polski. Kolejność scen w paczce to chronologia rozgrywki odtworzona
z wykresu scenariusza gry (trasa i odcinek każdej sceny są w jej nagłówku;
szczegóły i legenda tras w `spis-scen.md`). Przy robotach są listy broni
odtworzone z tabel gry (kolejność list broni w danych odpowiada kolejności
rekordów mechów; dopasowanie zweryfikowano na sygnaturach broni), a pełna
lista nazw broni z limitami jest w `04_bronie.md`. Limity scen są
wyłącznie limitami wyświetlania (okno 3×34); dłuższe od oryginału teksty
polskie obsługuje relokacja przy zapisie (pkt 6a). Widoki (v9)
przebudowane: postacie to prawdziwe postacie z encyklopedii gry
i mówcy scen (biosy w osobnym pliku), na górze pliku robotów jest
lista serii, a każda broń pokazuje mech(y), z których pochodzi;
cytaty bitewne są unikalne (bez powtórzeń). W v10: pliki robotów
zawierają już tylko nazwy z seriami (opisy robotów przeniesione do
biosów jako [Bio robota]); umiejętności, spirity, przedmioty
i encyklopedia rozdzielają nazwę i opis na osobne elementy
z osobnymi limitami; imiona/aliasy/serie to słownik pełnej pisowni
bez sztywnego limitu bajtowego JP. Format każdego elementu jest
jednoznaczny: krótkie linie kontekstu nad `limit:` (tylko do czytania —
wyjaśnione raz na górze każdego pliku, bez powtarzania przy każdym
elemencie), `JP:` (to tłumaczysz), `PL:` (tu piszesz po polsku);
w scenach nazwisko mówcy (`mówi:`) jest tylko kontekstem, a nawiasy 「」
dopisuje narzędzie (po `PL:` ich nie wpisujesz). W v14: cytaty z srvc.bin
mają dodatkowo linię `blok:` z numerem bloku w srvc.bin (pewny klucz
grupujący cytaty jednego mówcy). W v15: linia `mówi:` przy cytatach
bitewnych podaje już tylko PEWNEGO pilota/mecha (z dokładnych nazw broni
w całym bloku i encyklopedii ZKN) — przypuszczenia wycofano; brak linii
`mówi:` oznacza, że mówca nie wynika pewnie z danych (patrz nagłówek
pliku 02_cytaty_bitewne.md oraz LIMITY_Z.md §20).
W v16: aliasy różnych osób w `00_postacie.md` nie są już błędnie łączone
po samym tekście JP — każde pole odpowiada osobnemu rekordowi CHAR
(własne CHNN), więc np. サラ (Zeta / Gundam X / King Gainer) i レイ
(SEED / Eureka Seven) mają niezależne pola PL; przybyło 9 pól PL.
Menu wyboru w scenach mają teraz limit specjalny (3 osobne linie,
każda do 34 kolumn), a importer zachowuje wszystkie pary 「」 i zapisuje
każdą opcję w osobnej linii zamiast zawijać całość jednym ciągiem.
W v17: powtórzenia w scenach są rozpoznawane po rodzaju kwestii, mówcy
i pełnym tekście JP, a nie po samym JP. Identyczny napis u innego mówcy
ma własne pole PL — przybyło 2138 pól PL (sceny: 68220). Przykład:
sc. 8 el. 257 (szczekanie psa) i sc. 12 el. 203 (Kappei „One!”) mają
teraz niezależne tłumaczenia.
W v18 (Q15–Q17): nawiasy pełnoszerokie `＜…＞` nie są już traktowane jak
znacznik gry — są widocznym tekstem, więc tłumaczy się tekst w środku
(oba nawiasy zostają; importer pilnuje ich liczby). Znacznikiem ikony jest
tylko ASCII `<>` z liczbą (`<28>`, `<-5>`) i on jest w linii `tokeny:`.
Krótkie nazwy (spirity, umiejętności) mają limit **pola na ekranie**:
7 znaków w kolumnie spiritów (koszt SP przy 91 px), 10 w siatce
wyszukiwania umiejętności — zamiast dotychczasowej długości oryginału JP.
Puste `PL:` znaczy „bez zmian” (tekst japoński zostaje). Pomiar i źródła:
`docs/LIMITY_Z.md` §23. Przy okazji uzupełniono linie `tokeny:`: 118
elementów (głównie ％ w opisach umiejętności oraz ikony `<0>`, `<27>`,
`<28>` w biosach, cytatach, przedmiotach i tekstach UI) dostało teraz
wykaz znaczników, a 46 elementów straciło fałszywy wpis z `＜…＞`.
Ciągi paska spiritów (16 komórek, `05_umiejetnosci.md` el. 681–688)
mają w `limit:` wyraźną informację „zostaw puste” — dostaną osobny
mechanizm, dwuliterowe kody na komórkę.
W v19 (Q18): **pełne nazwy robotów.** Slot japoński w pliku gry nie jest
już limitem — 336 nazw w `03_roboty.md` ma teraz budżet 23 znaków zamiast
7–15 z pola JP. Pule nazw w COMPDATA przepakowuje nasze narzędzie
(`tools/apply_pl_robots.py`), więc „Hyaku Shiki” jest w porządku, a skróty
typu „H.Shiki” niepotrzebne. 23 znaki to granica **ekranu** (hipoteza:
tyle miały najdłuższe nazwy w wydaniu EN upstreamu; do potwierdzenia
w PCSX2). Bieg na prawdziwym `compdata.bn` i importer widoków opisuje
`docs/LIMITY_Z.md` §24 — stan: narzędzie gotowe, plik gry nie jest
jeszcze sprawdzony.
W v20 (doprecyzowanie po uwadze właściciela „przeczytałem i nie wiem, ile
mają mieć te pola”): **każda nazwa ma jedną, płaską liczbę znaków**, taką
samą dla całej grupy — komendy ducha 7 (kolumna z kosztem SP), umiejętności
pilota 10 (siatka wyszukiwania), nazwy robotów 23 (pełna nazwa). Koniec
z regułą „tyle, ile ma japońska nazwa”: liczba stoi w `limit:` i mówi też,
o które pole chodzi.
W v23 (Q18–Q20): **nazwy broni, części i map też są pełne.** Slot japoński
nie jest limitem: broń ma 20 znaków (kolumna broni mieści u samej gry
16 znaków JP pełnej szerokości, panel szczegółów 32 — „Moonlight Butterfly
i „Lód” się mieszczą), część 12 (wąski wiersz listy), mapa 24 (własny
rekord 256 B). „剣” i „爪” miały limit 2 znaków, czyli w praktyce żaden —
to był błąd i jest naprawiony. Nazwa japońska szersza niż ta liczba
zachowuje własny budżet bajtowy. Wszystkie nazwy z tej samej puli COMPDATA
mieszczą się w jej zapasie: 8 848 B, a najgorszy przypadek rośnie o 8 692 B
(roboty 3 201 + bronie 2 635 + części 2 856) — pomiar w `LIMITY_Z.md` §28.
W `05_umiejetnosci.md` wróciły budżety bajtowe 51 elementów, które były
połówkami zdań opisu (m.in. 18 i 56 znaków) — nazwą jest tylko element,
którego tekst jest prawdziwą nazwą umiejętności z tabeli gry; ten sam błąd
dotyczył 5 elementów, których tłumacz nie wypisał (69, 237, 239, 241, 243).
W v24 (Q21): w `02_cytaty_bitewne.md` jest opisana reguła podziału linii —
`\\n` łamie linię i liczy się jako 1 znak limitu, linia ma najwyżej **42
znaki** (najszersza linia, jaką rysuje sama gra: 23 699 z 23 703 cytatów
mieści się w 42 kolumnach; cztery japońskie oryginały mają 44–51), a linii
jest tyle, ile w oryginale — najwyżej 3. Pomiar: `LIMITY_Z.md` §29.
Szczegóły: dokumentacja projektu, plik `LIMITY_Z.md`.
W v25: naprawiono pominięcie narracji prologu. Do `widoki.zip` dodano
`00_narracje_prologu.md` z wszystkimi polami `rawt` z `MtV_ProS.BIN`;
fragmenty zdań są połączone w pełne elementy, a każdy element ma osobne
pola `JP:` i `PL:`.
"""


# The v21 evidence pass established the order of these nine newly recovered
# commands.  Keep that order when merging so existing translator element
# numbers remain stable.  The rows themselves always come from the ELF table,
# never from a hand-written copy of their Japanese descriptions.
SPIRIT_EVIDENCE_ORDER = (
    '熱血', '魂', 'ひらめき', '不屈', '鉄壁', '狙撃', '幸運', '努力', 'かく乱',
)


def finalize_view_package(view_files: dict[str, str],
                          spirit_rows: list[dict]) -> dict[str, str]:
    """Merge the complete ELF spirit table and apply the canonical repack.

    The initial render uses the compatibility seed described by
    ``_legacy_spirit_seed``.  This pass then performs the two historical
    additions in memory (evidence rows, then the complete table), retires
    duplicate 05 descriptions, and runs the same correction function exposed
    by ``repack_translator_package.py``.  Thus a fresh build does not depend on
    a previously shipped ZIP or on manual post-processing.
    """
    import add_spirits_to_package as add
    import repack_translator_package as rtp

    by_name = {row['name']: row for row in spirit_rows}
    ability_names = {row['name'] for row in spirit_rows
                     if row.get('kind') == 'ability'}
    previous_ability_names = rtp._ABILITY_NAMES
    if spirit_rows:
        # repack's name classifier must use this build's table, not a stale
        # JSON file left by an earlier package version.
        rtp._ABILITY_NAMES = ability_names

    def merge(rows: list[dict]) -> None:
        nonlocal view_files
        text = view_files[add.TARGET]
        added, _skipped, report = add.spirit_elements(rows, text)
        new_text, _count = add.update_count_line(text, report['added_rows'])
        if added:
            new_text = (new_text.rstrip('\n') + '\n\n' +
                        '\n'.join(added).rstrip('\n') + '\n')
        skills, retired = add.retire_skills_rows(
            view_files[add.SKILLS], new_text)
        if retired or 'element zbędny' in skills:
            skills = add.add_retire_note(skills)
        view_files = dict(view_files)
        view_files[add.TARGET] = new_text
        view_files[add.SKILLS] = skills

    try:
        if spirit_rows:
            merge([by_name[name] for name in SPIRIT_EVIDENCE_ORDER
                   if name in by_name])
            merge(spirit_rows)

        return {name: rtp.fix_file(name, text)[0]
                for name, text in view_files.items()}
    finally:
        rtp._ABILITY_NAMES = previous_ability_names


def main():
    scenes = load_scenes()
    import compdata_index as cdi
    chart = cdi.extract_scenario_chart(D / 'compdata.bn')
    scenes = annotate_scenes(scenes, chart)
    print(f'Scenario chart entries: {len(chart)}')
    print(f'Scenes: {len(scenes)}')
    scene_lines = sum(s['lines'] for s in scenes)
    print(f'Scene lines: {scene_lines}')

    # ZKN encyclopedia (needed for series data in spis-scen.md)
    zkn_all = []
    for fname in ['MtVZknKW.bin', 'MtVZknPt.bin', 'MtVZknRt.bin']:
        path = D / fname
        if path.is_file():
            entries = load_zkn(path)
            print(f'{fname}: {len(entries)} entries')
            zkn_all.extend(entries)
    print(f'Total ZKN entries: {len(zkn_all)}')

    name_to_series = build_series_map(zkn_all)
    scene_files = build_scene_files(scenes, name_to_series)
    scene_files['spis-scen.md'] = render_index(scenes, zkn_all)
    print(f'Scene files: {len(scene_files)}')

    # Spirits.  The complete ELF table is authoritative; the legacy seed is
    # used only to keep the initial element numbering compatible with v20+.
    spirits, spirit_descs = [], []
    render_spirits = []
    ability_names = set()
    slps_path = D / 'SLPS_258.87'
    if slps_path.is_file():
        spirits, spirit_descs = load_spirits(slps_path)
        seed = _legacy_spirit_seed(slps_path)
        by_name = {row['name']: row for row in spirits}
        # Use the seed only for ordering; its text and kind always come from
        # the authoritative table, never from a stale legacy pairing.
        render_spirits = [by_name[row['name']] for row in seed
                          if row['name'] in by_name] or spirits
        ability_names = {row['name'] for row in spirits
                         if row.get('kind') == 'ability'}
    print(f'Spirits: {len(spirits)}, spirit descriptions: {len(spirit_descs)}')

    # View rows.  MTV_PROS is a separate text surface: its rawt objects
    # must not go through the generic view classifier, or the opening
    # narration would be silently routed into an unrelated category.
    all_view_rows = load_all_view_rows()
    pros_path = D / PROS_FILE
    if not pros_path.is_file():
        raise FileNotFoundError(
            f'Required narration source is missing: {pros_path}')
    pros_rows = load_pros_narration(pros_path)
    print(f'View rows: {len(all_view_rows)}')
    print(f'Prologue narration: {len(pros_rows)} elements, '
          f'{sum(row["field_count"] for row in pros_rows)} rawt fields')

    speakers = []
    for sc in scenes:
        for p in sc.get('participants', []):
            if p not in speakers:
                speakers.append(p)
    view_files = build_view_files(all_view_rows, zkn_all, render_spirits,
                                  spirit_descs, speakers,
                                  ability_names=ability_names)
    view_files = {
        PROS_NARRATION_FILE: build_pros_narration_file(pros_rows),
        **view_files,
    }
    view_files = finalize_view_package(view_files, spirits)
    print(f'View files: {len(view_files)}')

    scene_elements, scene_slots = count_slots(scene_files)
    view_elements, view_slots = count_slots(view_files)
    print(f'Scene slots: {scene_slots}')
    print(f'View slots: {view_slots}')
    print(f'Total slots: {scene_slots + view_slots}')

    battle_quotes = len([r for r in all_view_rows if r.get('source') == 'srvc' and KAGI in r['text']])
    map_names = len(load_map_names_count())
    robots = len([e for e in zkn_all if e.get('kind') == 'ROBO'])
    chars = len([e for e in zkn_all if e.get('kind') == 'CHAR'])
    keywords = len([e for e in zkn_all if e.get('kind') == 'KYWD'])

    readme = build_readme(len(scenes), scene_lines,
                          len(all_view_rows) + len(pros_rows),
                          scene_slots, view_slots,
                          battle_quotes, map_names,
                          robots, chars, keywords, len(spirits))

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sc_zip = OUT_DIR / 'sceny.zip'
    with zipfile.ZipFile(sc_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name, text in scene_files.items():
            zf.writestr(name, text)
    print(f'Wrote {sc_zip} ({sc_zip.stat().st_size} bytes)')

    vw_zip = OUT_DIR / 'widoki.zip'
    with zipfile.ZipFile(vw_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name, text in view_files.items():
            zf.writestr(name, text)
    print(f'Wrote {vw_zip} ({vw_zip.stat().st_size} bytes)')

    readme_path = OUT_DIR / 'README.md'
    readme_path.write_text(readme, encoding='utf-8')
    print(f'Wrote {readme_path}')

    with zipfile.ZipFile(OUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('README.md', readme)
        zf.write(sc_zip, 'sceny.zip')
        zf.write(vw_zip, 'widoki.zip')
    print(f'Wrote {OUT_ZIP} ({OUT_ZIP.stat().st_size} bytes)')

    print(f'\nDone: {len(scenes)} scenes, {scene_slots} scene PL slots, '
          f'{view_slots} view PL slots, {scene_slots + view_slots} total')


def load_map_names_count() -> list:
    path = D / 'mapname.bin'
    if not path.is_file():
        return []
    with open(path, 'rb') as f:
        raw = f.read()
    names = []
    for i in range(0, len(raw), 256):
        seg = raw[i:i + 256].rstrip(b'\x00')
        try:
            s = seg.decode('cp932')
            if JP.search(s) and not re.match(r'^■\d+', s):
                names.append(s)
        except Exception:
            pass
    return names


if __name__ == '__main__':
    main()
