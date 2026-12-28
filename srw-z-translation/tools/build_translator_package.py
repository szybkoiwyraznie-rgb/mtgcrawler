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
VERSION = 6

EN_PATH = HERE / 'local' / 'inputs' / 'english_script.json'
EN_MAP: dict = {}


def load_en_map() -> dict:
    """retro-trans English (pinned fed4c8b analysis/english_script.json),
    keyed by (rec, off) -- the same record/offset keys as our STAGE rows.
    Clean entries only (no JP text, no control junk); missing -> no EN line."""
    if not EN_PATH.is_file():
        return {}
    raw = json.load(open(EN_PATH, encoding='utf-8'))
    out = {}
    for r in raw.get('rows', []):
        en = r.get('en') or ''
        if not en or JP.search(en) or any(ord(c) < 9 for c in en):
            continue
        out[(r.get('rec'), r.get('off'))] = en
    return out


def en_body(en_text: str) -> str:
    """Strip upstream 'Speaker\n「body」' framing like the JP rows have."""
    parts = en_text.split('\n', 1)
    body = parts[1] if len(parts) > 1 else en_text
    body = body.strip()
    for a, b in [('「', '」'), ('『', '』')]:
        if body.startswith(a) and body.endswith(b):
            body = body[1:-1].strip()
    return body

KAGI = u'「'
PAREN = u'（'
JP = re.compile(u'[぀-ゟ゠-ヿ一-鿿]')

# Dialogue box (upstream apply_script.py / measure_limits_z.py, docs/LIMITY_Z.md):
# 3 lines x 34 columns; placeholders expand at runtime. There is NO global
# character budget for SRW Z scenes (the old flat 270 was copied from SRW Y,
# whose engine wraps text entirely differently) -- each element carries its
# own measured budget: in-place slot bytes vs the 3x34 column box.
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

    min(slot bytes left after locked speaker + newline + brackets,
        3x34 columns - brackets - placeholder expansion).
    Polish dialogue encoding is 1 byte/char (docs/LIMITY_Z.md §1).
    """
    parts = row_text.split("\n")
    speaker = parts[0] if parts else ""
    body = "\n".join(parts[1:]) if len(parts) > 1 else ""
    token_extra = sum(ecols(t) - len(t) for t in TOKEN_RE.findall(body))
    byte_budget = slot - (jp_bytes(speaker) + 1 + 4)
    col_budget = BOX_LINES * BOX_WIDTH - 4 - token_extra
    return max(0, min(byte_budget, col_budget))

TOKEN_RE = re.compile(r'%[sd]|＠\d|％|＃|\{[^}]*\}|＜[^＞]+＞|\$[A-Za-z][A-Za-z0-9]*'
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


def load_spirits(path: Path) -> list[dict]:
    """Load spirit names and descriptions from SLPS_258.87.

    The spirit data lives in a contiguous string block (0x335e80–0x337600).
    Pattern per spirit: full name, description, abbreviation, then next name.
    Abbreviations are single hiragana/kanji characters (1-2 bytes in cp932).
    """
    with open(path, 'rb') as f:
        raw = f.read()

    # Scan the spirit region for (name, description) pairs
    start, end = 0x335e80, 0x337600
    pos = start
    spirits = []

    # Collect all NUL-terminated strings in the region
    strings = []
    while pos < end:
        str_end = raw.find(b'\x00', pos, end)
        if str_end == -1:
            break
        length = str_end - pos
        if length > 0:
            try:
                s = raw[pos:str_end].decode('cp932', errors='replace')
                strings.append((pos, s))
            except:
                pass
        pos = str_end + 1

    # Pattern: name (short) → [abbreviation (1 char)] → description (long, has newline)
    # Abbreviations are 1-char strings that follow a multi-char name.
    for i in range(len(strings) - 2):
        _, s1 = strings[i]
        _, s2 = strings[i + 1]
        _, s3 = strings[i + 2]
        # Name: short, has Japanese, no newline, no punctuation
        if len(s1) <= 8 and JP.search(s1) and '\n' not in s1 and len(s1) >= 1:
            if not any(c in s1 for c in ['（', '）', '「', '」', '、', '。', '，']):
                # Skip 1-char abbreviations: if s1 is 1 char and the previous
                # string is a multi-char Japanese name, s1 is an abbreviation.
                if len(s1) == 1 and i > 0:
                    prev = strings[i - 1][1]
                    if len(prev) >= 2 and JP.search(prev) and '\n' not in prev:
                        continue
                # Description: if s2 is a 1-char abbreviation (not a real name),
                # description is s3; otherwise description is s2.
                if len(s2) == 1 and i + 2 < len(strings):
                    # s2 is likely an abbreviation — use s3 as description
                    desc = s3
                else:
                    desc = s2
                if len(desc) > 10 and '\n' in desc:
                    spirits.append({
                        'name': s1,
                        'off': strings[i][0],
                        'text': desc,
                    })

    # Also get spirit descriptions from the ELF text segments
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
            label_text = f'Dialog - {speaker}'
            jp = body
        elif parsed_narr:
            speaker, body = parsed_narr
            label_text = f'Narracja - {speaker}'
            jp = body
        else:
            continue

        if not jp:
            continue

        lines += render_text(f'{index}. [{label_text}] ', jp)
        lines.append('   limit: ' + scene_limit(text, row['slot']))
        found = tokens(jp)
        if found:
            lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))

        repeat = seen_lines.get(jp)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                         f'tłumaczenie dziedziczy się samo)')
            continue
        seen_lines[jp] = index

        en_text = EN_MAP.get((row.get('rec'), row.get('off')))
        if en_text:
            eb = en_body(en_text)
            if eb:
                el = eb.split('\n')
                lines.append('   EN: ' + el[0].strip())
                for extra in el[1:]:
                    lines.append('   ' + extra.strip())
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
                     'Każda kwestia ma własny `limit:` pod sobą (zmierzony budżet '
                     'miejsca w grze dla tego wiersza — patrz README pakietu). '
                     'Polski tekst wpisujesz w jednej linii po `PL:` — łamaniem '
                     'linii (kubełek 3×34) zajmują się narzędzia.', '']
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
    ('00_postacie.md', 'Postacie', 'names_short'),
    ('01_biosy.md', 'Biosy i opisy', 'bios'),
    ('02_cytaty_bitewne.md', 'Cytaty bitewne', 'battle_quotes'),
    ('03_roboty.md', 'Roboty — mechy, serie, opisy, bronie', 'robots'),
    ('04_bronie.md', 'Bronia — wszystkie bronie po mechach', 'weapons'),
    ('05_umiejetnosci.md', 'Umiejętności', 'skills'),
    ('06_spirity.md', 'Spirity (duchy)', 'spirits'),
    ('07_przedmioty.md', 'Przedmioty i części', 'items'),
    ('08_interfejs.md', 'Interfejs i UI', 'ui'),
    ('09_encyklopedia.md', 'Encyklopedia — terminy', 'keywords'),
    ('10_synopsy.md', 'Synopsy etapów', 'synopses'),
    ('11_nazwy_map.md', 'Nazwy map', 'map_names'),
]


def categorize_view_rows(rows: list[dict], source: str) -> dict[str, list[dict]]:
    cats: dict[str, list[dict]] = collections.defaultdict(list)
    for row in rows:
        text = row['text']
        if not is_clean_text(text):
            continue
        if source == 'HSFC':
            cats['synopses'].append(row)
            continue
        if source == 'mapname':
            cats['map_names'].append(row)
            continue
        if source == 'srvc':
            if KAGI in text:
                cats['battle_quotes'].append(row)
            continue
        if source == 'SLPS':
            has_newline = '\n' in text
            length = len(text)
            if any(kw in text for kw in ['移動力', '命中率', '回避率', '気力',
                                         '精神', 'ダメージ', '補正', '無効化',
                                         'クリティカル', '援護', 'ヒット',
                                         'サイズ差', 'レベル']):
                cats['skills'].append(row)
            elif any(kw in text for kw in ['選択', '確認', 'キャンセル', '決定', '戻る',
                                           'メニュー', '一覧', '表示', '設定']):
                cats['ui'].append(row)
            elif has_newline and length > 20:
                cats['bios'].append(row)
            elif length < 30:
                cats['names_short'].append(row)
            else:
                cats['ui'].append(row)
            continue
        # compdata.bn — pool strings. Weapons and mechs are extracted via
        # the REAL index structures (compdata_index.py), NOT keyword matching.
        # Here we only categorize the remaining pool strings (items, skills,
        # UI, bios) by structural properties.
        has_kagi = KAGI in text
        has_newline = '\n' in text
        length = len(text)

        # Skill descriptions (multi-line with skill-related keywords)
        if has_newline and length > 20 and any(kw in text for kw in [
                '移動力', '命中率', '回避率', '気力', '精神', 'ダメージ',
                '補正', '無効化', 'クリティカル', '援護', 'ヒット',
                'サイズ差', 'レベル', 'ＥＮ', 'ＨＰ', '能力']):
            cats['skills'].append(row)
            continue

        # UI text (menu commands, system messages)
        if any(kw in text for kw in ['選択', '確認', 'キャンセル', '決定', '戻る',
                                     'メニュー', '一覧', '表示', '設定', 'セーブ',
                                     'ロード', '終了', '開始', '続行', '入力']):
            cats['ui'].append(row)
            continue

        # Items (short, no newline, looks like an item/part name)
        if not has_newline and length < 30 and not has_kagi:
            cats['items'].append(row)
            continue

        # Bios (multi-line, longer)
        if has_newline and length > 30:
            cats['bios'].append(row)
            continue

        # Long text → UI
        if length >= 60:
            cats['ui'].append(row)
            continue

        # Short names (character/unit names from pool)
        cats['names_short'].append(row)
    return cats


def build_index_based_robots_weapons(compdata_path: Path, zkn_entries: list[dict]):
    """Build robot and weapon view data from the REAL index structures.

    Uses compdata_index.py to extract:
      - mech records with their weapon lists (via w[1] offset into weapon region)
      - weapon records (pointer-indexed, w[0]==w[1]=name)
      - encyclopedia entries (ROBO/CHAR/KYWD with series from PRDC chunk)

    Returns:
      robots_data: list of {name, series, description, weapons: [...], configs: N}
      weapons_data: list of {mech, weapon} pairs (one row per weapon per mech)
    """
    import compdata_index as cdi

    cd = cdi.extract_all(str(compdata_path))
    mech_weapons = cdi.group_mech_weapons(cd['mech_weapons'])

    # Build robot entries with series from encyclopedia
    robo_zkn = {}
    for e in zkn_entries:
        if e.get('kind') == 'ROBO':
            name = cdi.zkn_entry_name(e)
            if name:
                robo_zkn[name] = e

    robots_data = []
    for mech_name, data in mech_weapons.items():
        zkn_entry = robo_zkn.get(mech_name)
        series = cdi.zkn_entry_series(zkn_entry) if zkn_entry else ''
        desc = cdi.zkn_entry_description(zkn_entry) if zkn_entry else ''
        robots_data.append({
            'name': mech_name,
            'series': series,
            'description': desc,
            'weapons': data['weapons'],
            'configs': len(data['configs']),
        })

    # Weapons view: the complete weapon array from COMPDATA, one row per
    # record (the renderer dedups by name). Per-mech lists are not shown:
    # the mech->list linkage cannot be derived reliably from the game
    # data (see compdata_index.link_mech_weapons), so robot entries carry
    # no weapon lists instead of guessed ones.
    weapons_data = [{'mech': '', 'weapon': w['name']} for w in cd['weapons']]

    return robots_data, weapons_data


def categorize_zkn(entries: list[dict]) -> dict[str, list[dict]]:
    cats: dict[str, list[dict]] = collections.defaultdict(list)
    for entry in entries:
        kind = entry.get('kind', '')
        fields = entry.get('fields', {})
        if kind == 'ROBO':
            cats['robots'].append(entry)
        elif kind == 'CHAR':
            cats['names_short'].append(entry)
        elif kind == 'KYWD':
            cats['keywords'].append(entry)
    return cats


def view_limit(cats: str, text: str) -> str:
    """Per-element limit for view (non-STAGE) surfaces. Measured rules in
    docs/LIMITY_Z.md §2-4; no invented category constants any more.

    battle_quotes: upstream invariant is EXACT byte length vs the JP
    string (srvc_apply.py) -- budget is this element's JP byte length
    minus the 「」 brackets the apply tool adds back.
    everything else: conservative JP-byte-length budget (1 B per PL char),
    which always fits in place; pool repacking adds shared headroom.
    """
    n = jp_bytes(text or "")
    if cats == 'battle_quotes':
        return (f'do {max(0, n - 4)} znaków (mniej wolno, więcej nie — '
                f'ten sam rozmiar bajtowy co oryginał JP)')
    return f'do {n} znaków (długość oryginału JP w bajtach)'


def render_view_element(index: int, row: dict, cats: str, seen: dict) -> list[str]:
    label_map = {
        'names_short': 'Imię',
        'bios': 'Opis',
        'battle_quotes': 'Cytat bitewny',
        'robots': 'Robot',
        'weapons': 'Bronia',
        'skills': 'Umiejętność',
        'spirits': 'Spirit',
        'items': 'Przedmiot',
        'ui': 'Tekst interfejsu',
        'keywords': 'Termin',
        'synopses': 'Synopsis',
        'map_names': 'Nazwa mapy',
    }
    label = label_map.get(cats, 'Tekst')

    # Spirits: name is the label, description is the text
    if cats == 'spirits' and 'name' in row:
        name = row['name']
        text = row['text']
        lines = [f'{index}. [{label}] {name}']
        lines += render_text('   ', text)
        lines.append('   limit: ' + view_limit(cats, text))
        found = tokens(text)
        if found:
            lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))
        repeat = seen.get(name)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                         f'tłumaczenie dziedziczy się samo)')
            return lines
        seen[name] = index
        lines.append('   PL:')
        return lines

    text = row['text']
    lines = render_text(f'{index}. [{label}] ', text)
    lines.append('   limit: ' + view_limit(cats, text))
    found = tokens(text)
    if found:
        lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))
    repeat = seen.get(text)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[text] = index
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
        repeat = seen.get(chfn)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic)')
            return lines
        seen[chfn] = index
        lines.append('   PL:')
        return lines
    return []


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
    """Render a robot entry with series, description, and weapons."""
    name = robot['name']
    series = robot.get('series', '')
    desc = robot.get('description', '')
    weapons = robot.get('weapons', [])
    configs = robot.get('configs', 0)

    lines = [f'{index}. [Robot] {name}']
    if series:
        lines.append(f'   seria: {series}')
    lines.append(f'   config: {configs}')
    if weapons:
        lines.append(f'   bronie ({len(weapons)}):')
        for w in weapons:
            lines.append(f'     - {w}')
    lines += render_text('   ', desc) if desc else []
    lines.append('   limit: ' + view_limit('robots', desc or name))
    repeat = seen.get(name)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[name] = index
    lines.append('   PL:')
    return lines


def render_weapon_element(index: int, weapon_row: dict, seen: dict) -> list[str]:
    """Render a weapon entry grouped by mech."""
    mech = weapon_row.get('mech', '')
    weapon = weapon_row['weapon']
    lines = [f'{index}. [Bronia] {weapon}']
    if mech:
        lines.append(f'   mech: {mech}')
    lines.append('   limit: ' + view_limit('weapons', weapon))
    repeat = seen.get(weapon)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[weapon] = index
    lines.append('   PL:')
    return lines


def build_view_files(rows: list[dict], zkn_all: list[dict],
                     spirits: list[dict], spirit_descs: list[dict]) -> dict[str, str]:
    by_source = collections.defaultdict(list)
    for row in rows:
        by_source[row['source']].append(row)

    all_cats = collections.defaultdict(list)
    for source, src_rows in by_source.items():
        c = categorize_view_rows(src_rows, source)
        for cat, cat_rows in c.items():
            all_cats[cat].extend(cat_rows)

    # ZKN entries (characters, keywords)
    zkn_cats = categorize_zkn(zkn_all)
    for cat, entries in zkn_cats.items():
        all_cats[cat].extend(entries)

    # Spirits
    all_cats['spirits'] = spirits
    all_cats['skills'].extend(spirit_descs)

    # Index-based robots and weapons (from compdata.bn index structures)
    robots_data, weapons_data = build_index_based_robots_weapons(
        D / 'compdata.bn', zkn_all)

    files: dict[str, str] = {}
    for filename, title, cat in VIEW_FILES:
        if cat == 'robots':
            # Use index-based robot data
            lines = [f'# {title} — SRW Z', '',
                     f'{len(robots_data)} robotów. Wyświetlone w kolejności '
                     f'indeksów z COMPDATA.BN.',
                     'Każdy robot ma: nazwę, serię (franchise) i opis. '
                    'List broni przy robotach nie ma — powiązanie mech→broń '
                    'w danych gry nie da się wiarygodnie odtworzyć (wskaźniki '
                    'są współdzielone między mechami), więc je pomijamy zamiast '
                    'zgadywać. Pełna lista broni: plik 04_bronie.md.',
                     'Polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen: dict = {}
            for index, robot in enumerate(robots_data, start=1):
                lines += render_robot_element(index, robot, seen)
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        if cat == 'weapons':
            # Use index-based weapon data
            lines = [f'# {title} — SRW Z', '',
                     f'{len(weapons_data)} rekordów broni z danych gry '
                     f'(kolejność jak w pliku gry; powtarzające się nazwy '
                     f'mają oznaczenie powtórzenia i dziedziczą tłumaczenie).',
                     'Każda broń ma nazwę. Przypisania broń→mech nie ma '
                     '(patrz 03_roboty.md).',
                     'Polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści '
                     'pole w grze.', '']
            seen: dict = {}
            for index, wrow in enumerate(weapons_data, start=1):
                lines += render_weapon_element(index, wrow, seen)
                lines.append('')
            files[filename] = '\n'.join(lines).rstrip() + '\n'
            continue

        cat_rows = all_cats.get(cat, [])
        if not cat_rows:
            continue
        lines = [f'# {title} — SRW Z', '',
                 f'{len(cat_rows)} elementów. Kolejność jest kolejnością gry.',
                 'Polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści pole '
                 'w grze.', '']
        seen: dict = {}
        is_zkn = cat in ('keywords',) or (cat == 'names_short' and
             any(isinstance(r, dict) and 'fields' in r for r in cat_rows))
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
2. Rozpakowujesz **`widoki.zip`** — nazwy, biosy, cytaty bitewne, roboty, bronie,
   umiejętności, spirity, przedmioty, interfejs, encyklopedia, synopsy, nazwy map.
   Do wpisania: **{view_slots} linii `PL:`** (razem w całym pakiecie
   **{scene_slots + view_slots}**).
3. Pod japońskim tekstem jest linia `PL:` — **polski wpisujesz po `PL:`**. Nad nią
   może być linia `EN:` z angielskim tłumaczeniem retro-trans (tylko jako pomoc
   przy zrozumieniu; nie wpisujesz tam nic). Brak linii `EN:` przy kwestii znaczy,
   że tłumaczenia angielskiego tej kwestii upstream nie ma.
4. Odsyłasz pliki **tak jak są** (może być zip). Nie zmieniasz nazw plików, numerów
   ani linii japońskich.

## 1. Jak wygląda jeden element

```text
14. [Dialog - ヘンケン] 「ん…？」
   limit: do 61 znaków
   PL:
```

Liczba przy `limit:` jest **inna dla każdego elementu** — to zmierzony budżet
miejsca tego konkretnego tekstu w grze (pkt 3). Przykład wyżej jest ilustracyjny.

- Pierwsza linia: numer, kto mówi (`[Dialog - imię]`, `[Narracja - imię]`…)
  i tekst japoński. Jeśli japoński ma kilka linii, kolejne linie są **wcięte trzema
  spacjami**.
- `limit:` — ile polskich znaków mieści się w grze (patrz punkt 3). Jedna liczba.
- `tokeny:` — kody gry, które zostają nietknięte.
- `EN:` — angielskie tłumaczenie retro-trans (gdy ta kwestia je ma); tylko do
  czytania, nic tu nie wpisujesz.
- `PL:` — tu wpisujesz polski, w tej samej linii co znacznik.

## 2. Zasady

1. **Piszesz tylko po `PL:`.** Linia japońska nad `PL:` jest nienaruszalna — po niej
   narzędzia znajdują miejsce w grze.
2. **Nie zmieniasz numerów ani kolejności elementów** (`1.`, `2.`, `3.`).
3. **Cały tekst jednej kwestii wpisujesz w jednej linii po `PL:`** — nie łamiesz linii
   i nie liczysz, gdzie wypada przejście do następnej. Łamaniem i wcięciami zajmują się
   narzędzia. Liczysz tylko znaki: `limit:` podaje, ile ich wolno.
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
   odtwarzają narzędzia — Ty piszesz sam tekst.

## 3. Limity

`limit:` podaje **liczbę polskich znaków, jaka mieści się w grze w miejscu tego
tekstu**. Limity są zmierzone na plikach gry (dokumentacja projektu
`docs/LIMITY_Z.md`); nie ma jednej liczby dla wszystkich kwestii.

- **Dialogi i narracja (`sceny.zip`):** okno gry to **3 linie × 34 kolumny**.
  Limit przy kwestii to mniejsza z dwóch wartości: ile bajtów ma jej miejsce
  w pliku gry po odjęciu mówcy (zablokowany) i nawiasów, oraz ile znaków mieści
  okno po odjęciu rozwinięć tokenów (`$n` zajmuje 7 kolumn, `$F` 14, choć widać
  2 znaki). Typowo wychodzi ok. 60 znaków, maksymnie ok. 98. Jeśli Twój tekst
  jest dłuższy, **skróć sensownie** — narzędzie odrzuci dłuższy przed zapisem
  i powie dlaczego.
- **Cytaty bitewne (`02_cytaty_bitewne.md`):** gra pobiera je po przesunięciach
  bajtowych, więc polski tekst musi mieć **dokładnie tyle bajtów co oryginał
  japoński** (mniej wolno — dopełniamy, więcej nie wolno). Limit przy cytacie
  to jego własny budżet; zwykle to kilkanaście–kilkadziesiąt znaków.
- **Nazwy, opisy, UI, roboty, bronie, synopsy, mapy (`widoki.zip`):** limit to
  długość oryginału japońskiego wyrażona w bajtach (polski znak = 1 bajt).
  Trzymanie się tej liczby zawsze się mieści; dłuższe nazwy wymagają
  przepakowania puli gry i będą obsługiwane osobno — nie przekraczaj limitu
  bez konsultacji.
- Tokeny `$n`, `$F`, `$c` itd. liczą się z **rozwiniętą** szerokością, nie
  z liczbą znaków. Przy `$c` (nazwa drużyny gracza) zostaw dodatkowy zapas.

## 4. Polskie znaki

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` są przygotowane w polskiej czcionce
projektu (glify w ELF gry, kodowanie jednym bajtem na znak w dialogach).
Stanowczo: **oczekujemy na potwierdzenie w emulatorze PCSX2** — test na
prawdziwej grze jeszcze nie wrócił, więc jeśli po patchu zobaczysz krzaczki
albo brak znaków, zgłoś to ze screenami zamiast zgadywać. Poza polskimi
literami nie używaj znaków spoza zwykłego ASCII i japońskiej interpunkcji.
Zamiast myślnika `—` pisz `-`. Nawiasy `「」` i `（）` dopisuje narzędzie —
nie wpisuj ich po `PL:`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabuła w kolejności rozgrywki: prologi Setsuko i Rand, wspólna fabuła, rozgałęzienia (Pacyfik/Gallia, ścieżki A/B, ZEUTH/ZAFT) |
| `widoki.zip` | 12 plików: postacie, biosy, cytaty, roboty, bronie, umiejętności, spirity, przedmioty, interfejs, encyklopedia, synopsy, nazwy map |
| `spis-scen.md` | Spis wszystkich scen (w `sceny.zip`) |

## 6. Mechanizm patchowania

Po wypełnieniu wszystkich `PL:` zwróć pliki MD z `sceny.zip` **i** z `widoki.zip`.

**a) Dialogi (`stage.bin`) — działa**

    python3 tools/apply_pl_translation.py --md-dir <folder_z_md> --iso <moje.iso>

Narzędzie zawija polski tekst do okna 3×34, koduje polskie litery na bajty
dialogowe, dokłada nawiasy i **odrzuca przed zapisem** kwestie dłuższe niż
limit (z raportem, która i dlaczego). Potem woła vendored `apply_script.py`.

**b) Widoki (nazwy/opisy/UI/cytaty) — zwrot zbieramy, wgrywanie w budowie**

Nie ma jeszcze narzędzia MD→gra dla widoków (pula COMPDATA, ELF, SRVC, ZKN,
MAPNAME mają osobne mechanizmy upstream i własne limity z pkt 3). Wypełnione
pliki `widoki` przechowujemy i wgramy, gdy narzędzia powstaną — dlatego limity
w widokach są konserwatywne (zapas po stronie oryginału JP).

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

## 8. Wersja

Wersja {VERSION}: pełny pakiet z wszystkimi tekstami z plików gry; limity
per element zmierzone na plikach gry (koniec z jedną liczbą 270 dla wszystkiego).
Uwagi do tej wersji: kolumna EN (retro-trans) jest przy większości kwestii
dialogowych; przy brakujących liniach EN celowo ich nie ma. Widoki nie mają
kolumny EN. Kolejność scen w paczce to chronologia rozgrywki odtworzona
z wykresu scenariusza gry (trasa i odcinek każdej sceny są w jej nagłówku;
szczegóły i legenda tras w `spis-scen.md`). Przy robotach nie ma list broni:
powiązania mech→broń nie da się wiarygodnie odtworzyć z danych gry, więc
je pomijamy zamiast zgadywać (pełna lista broni jest w `04_bronie.md`).
Szczegóły: dokumentacja projektu, plik `LIMITY_Z.md`.
"""


def main():
    scenes = load_scenes()
    import compdata_index as cdi
    chart = cdi.extract_scenario_chart(D / 'compdata.bn')
    scenes = annotate_scenes(scenes, chart)
    print(f'Scenario chart entries: {len(chart)}')
    EN_MAP.update(load_en_map())
    print(f'EN reference rows: {len(EN_MAP)}')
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

    # Spirits
    spirits, spirit_descs = [], []
    slps_path = D / 'SLPS_258.87'
    if slps_path.is_file():
        spirits, spirit_descs = load_spirits(slps_path)
    print(f'Spirits: {len(spirits)}, spirit descriptions: {len(spirit_descs)}')

    # View rows
    all_view_rows = load_all_view_rows()
    print(f'View rows: {len(all_view_rows)}')

    view_files = build_view_files(all_view_rows, zkn_all, spirits, spirit_descs)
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

    readme = build_readme(len(scenes), scene_lines, len(all_view_rows),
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
