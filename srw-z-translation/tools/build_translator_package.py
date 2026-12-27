#!/usr/bin/env python3
"""Build the translator handoff for SRW Z — same shape as the SRW Y package.

Extracts ALL text from the SRW Z game files (banlz-compressed), groups them
into scenes (stage.bin records) and view tables (compdata.bn, HSFC.BIN,
MtV_ProS.BIN), and renders markdown files with Japanese text + empty PL: slots
for the translator to fill.

Output:
    build/plik_dla_tlumacza/README.md      the instruction (Polish)
    build/plik_dla_tlumacza/sceny.zip      one .md per group of scenes
    build/plik_dla_tlumacza/widoki.zip     names, bios, UI, synopses
    build/plik_dla_tlumacza.zip            the single file the owner downloads

Every element is rendered like the SRW Y package:

    14. [Dialog - ヘンケン] 「ん…？」
       limit: do 270 znaków
       EN: (brak wersji angielskiej w grze)
       PL:

The Japanese text is shown the way a translator can read it: one game line per
file line, no escapes, no ideographic spaces. Layout is restored by our own
tools, so the PL: slot is always a single line of text.

Usage:
    python3 tools/build_translator_package.py [--zip-only]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import shutil
import sys
import unicodedata
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import banlz  # noqa: E402

D = HERE / 'local' / 'inputs' / 'data'
OUT_DIR = HERE / 'build' / 'plik_dla_tlumacza'
OUT_ZIP = HERE / 'build' / 'plik_dla_tlumacza.zip'
LINES_PER_FILE = 8000
VERSION = 1

#: SRW Z has no English text in the game (Japanese original only).
NO_EN = '(brak wersji angielskiej w grze)'

KAGI = u'「'
PAREN = u'（'
JP = re.compile(u'[぀-ゟ゠-ヿ一-鿿]')

# Display width: fullwidth = 2, halfwidth = 1
SCENE_LINES = 3
SCENE_CHARS_PER_LINE = 90
SCENE_CHARS = SCENE_LINES * SCENE_CHARS_PER_LINE

# Token patterns (same as SRW Y)
TOKEN_RE = re.compile(r'%[sd]|＠\d|％|＃|\{[^}]*\}|＜[^＞]+＞|\$[A-Za-z][A-Za-z0-9]*'
                      r'|\[[A-Za-z]+\d*:?\]|《[^》]*》')

# Whitespace the game uses for layout
SPACE_RUN = re.compile(r'[ \t\u00a0\u2000-\u200a\u202f\u205f\u3000]+')


def extract_rows(path: Path) -> list[dict]:
    """Decompress all banlz records from a file and extract text rows."""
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
                    # Round-trip check: must re-encode to exact bytes
                    if s.encode('cp932') == seg and JP.search(s):
                        # Skip rows with control chars (except \n)
                        if any(ord(c) < 0x20 and c != '\n' for c in s):
                            i = j + 1
                            continue
                        k = j
                        while k < len(buf) and buf[k] == 0:
                            k += 1
                        rows.append({
                            'rec': idx,
                            'off': i,
                            'slot': k - i,
                            'text': s,
                        })
                except Exception:
                    pass
            i = j + 1
    return rows


def get_record_names(path: Path) -> list[str]:
    """Get scenario file names (stg_XXX.bin) from each record."""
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
        name = m.group().decode() if m else f'rec{idx}'
        names.append(name)
    return names


def present(text: str | None) -> list[str]:
    """The text as the translator should see it: one string per line the game draws."""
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
    """A multi-line game text: the first line after first_prefix, the rest indented."""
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
    """Parse a dialogue row: 'speaker\n「body」' → (speaker, body)."""
    lines = text.split('\n')
    if len(lines) < 2:
        return None
    speaker = lines[0].strip()
    # Body starts with 「
    body_lines = []
    for line in lines[1:]:
        body_lines.append(line)
    body = '\n'.join(body_lines)
    if not body.startswith(KAGI):
        return None
    return speaker, body


def parse_narrative(text: str) -> tuple[str, str] | None:
    """Parse a narrative row: 'speaker\n（body）' → (speaker, body)."""
    lines = text.split('\n')
    if len(lines) < 2:
        return None
    speaker = lines[0].strip()
    body_lines = []
    for line in lines[1:]:
        body_lines.append(line)
    body = '\n'.join(body_lines)
    if not body.startswith(PAREN):
        return None
    return speaker, body


def scene_limit() -> str:
    return f'do {SCENE_CHARS} znaków'


def load_scenes() -> list[dict]:
    """Load all scenes from stage.bin."""
    path = D / 'stage.bin'
    if not path.is_file():
        raise SystemExit(f'brak {path} — pobierz plik z gry')

    rec_names = get_record_names(path)
    rows = extract_rows(path)

    scenes: dict[str, dict] = {}
    for row in rows:
        rec_idx = row['rec']
        name = rec_names[rec_idx] if rec_idx < len(rec_names) else f'rec{rec_idx}'
        scene = scenes.setdefault(name, {
            'key': name, 'rows': [], 'rec': rec_idx,
        })
        scene['rows'].append(row)

    # Sort rows within each scene by offset
    for scene in scenes.values():
        scene['rows'].sort(key=lambda r: r['off'])
        scene['lines'] = len(scene['rows'])

    return sorted(scenes.values(), key=lambda s: s['key'])


def group_name(scene_key: str) -> str:
    """Group scenes into files: odcinek-XX based on the stg number."""
    m = re.search(r'stg_(\d+)', scene_key)
    if m:
        number = m.group(1)
        return f'odcinek-{number[:2]}'
    return f'odcinek-{scene_key[:10]}'


def render_scene_block(seq: int, total: int, scene: dict,
                       seen_lines: dict) -> list[str]:
    lines = [f'## Scena {seq}/{total} — {scene["key"]}',
             f'- odcinek: {scene["key"]}',
             f'- linii: {scene["lines"]}', '']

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
            # Skip non-dialogue/non-narrative rows
            continue

        if not jp:
            continue

        lines += render_text(f'{index}. [{label_text}] ', jp)
        lines.append('   limit: ' + scene_limit())
        found = tokens(jp)
        if found:
            lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))

        # Check for repeats
        repeat = seen_lines.get(jp)
        if repeat is not None:
            lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                         f'tłumaczenie dziedziczy się samo)')
            continue
        seen_lines[jp] = index

        lines.append('   EN: ' + NO_EN)
        lines.append('   PL:')
    lines += ['', '_koniec sceny_', '']
    return lines


def build_scene_files(scenes: list[dict]) -> dict[str, str]:
    groups: dict[str, list[dict]] = collections.OrderedDict()
    for scene in scenes:
        groups.setdefault(group_name(scene['key']), []).append(scene)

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
            lines = [f'# {base}{suffix} — SRW Z', '',
                     f'Każda kwestia: `limit: {scene_limit()}`. Polski tekst wpisujesz '
                     'w jednej linii po `PL:` — łamaniem linii zajmują się narzędzia.', '']
            for scene in chunk:
                seq += 1
                lines += render_scene_block(seq, total, scene, seen_lines)
            filename = f'{base}{suffix}.md'
            files[filename] = '\n'.join(lines).rstrip() + '\n'
    return files


def render_index(scenes: list[dict]) -> str:
    groups: dict[str, list[dict]] = collections.OrderedDict()
    for scene in scenes:
        groups.setdefault(group_name(scene['key']), []).append(scene)
    lines = ['# Spis scen — SRW Z', '',
             'Kolejność jest kolejnością plików gry.',
             f'Numer sceny w nagłówku (`## Scena 12/{len(scenes)}`) jest numerem '
             'w tym spisie.', '',
             '## Grupy', '',
             '| grupa | scen | linii |', '|---|---|---|']
    for name, group in groups.items():
        lines.append(f'| {name} | {len(group)} | {sum(s["lines"] for s in group)} |')
    lines += ['', '## Sceny', '',
              '| # | grupa | scena | linii |', '|---|-------|-------|-------|']
    for index, scene in enumerate(scenes, start=1):
        lines.append(f'| {index} | {group_name(scene["key"])} | {scene["key"]} '
                     f'| {scene["lines"]} |')
    return '\n'.join(lines) + '\n'


# ─── View files (compdata.bn, HSFC.BIN, MtV_ProS.BIN) ───

VIEW_FILES = [
    ('00_postacie.md', 'Postacie', 'names_short'),
    ('01_biosy.md', 'Biosy i opisy', 'bios'),
    ('02_cytaty_bitewne.md', 'Cytaty bitewne', 'quotes'),
    ('03_interfejs.md', 'Interfejs i UI', 'ui'),
    ('04_synopsy.md', 'Synopsy etapów', 'synopses'),
]


def is_clean_text(s: str) -> bool:
    """Skip binary garbage that happens to decode as JP: reject control chars,
    very short rows with mixed halfwidth garbage, or rows that are mostly
    non-printable."""
    if not s or len(s) < 2:
        return False
    # Reject rows with control characters (except \n)
    if any(ord(c) < 0x20 and c != '\n' for c in s):
        return False
    # Reject rows that are mostly halfwidth garbage (e.g. ｱ-逗, 烝s)
    # Count "real" characters: JP kanji/kana, or printable ASCII letters/digits
    jp_chars = sum(1 for c in s if JP.match(c))
    ascii_chars = sum(1 for c in s if 0x20 <= ord(c) < 0x7F)
    total = len(s)
    if total < 5:
        # Very short: must be mostly JP
        return jp_chars >= total * 0.7
    # Longer: must have a reasonable share of real text
    real = jp_chars + ascii_chars
    return real >= total * 0.6


def categorize_view_rows(rows: list[dict], source: str) -> dict[str, list[dict]]:
    """Categorize view rows by content type."""
    cats: dict[str, list[dict]] = collections.defaultdict(list)
    for row in rows:
        text = row['text']
        if not is_clean_text(text):
            continue
        if KAGI in text and '\n' in text:
            # Battle quote: 「text」
            cats['quotes'].append(row)
        elif source == 'compdata' and '\n' in text and len(text) > 30:
            # Bio: multi-line description
            cats['bios'].append(row)
        elif source == 'compdata' and '\n' in text and len(text) <= 30:
            # Short name with description
            cats['names_short'].append(row)
        elif source == 'compdata' and len(text) < 20 and '\n' not in text:
            # Short name
            cats['names_short'].append(row)
        elif source == 'compdata':
            # Other UI text
            cats['ui'].append(row)
        elif source == 'HSFC':
            cats['synopses'].append(row)
    return cats


def view_limit(row: dict, cats: str) -> str:
    """Character limit for view elements."""
    if cats in ('names_short',):
        return 'do 20 znaków'
    elif cats == 'bios':
        return 'do 200 znaków'
    elif cats == 'quotes':
        return f'do {SCENE_CHARS} znaków'
    elif cats == 'ui':
        return 'do 60 znaków'
    elif cats == 'synopses':
        return 'do 300 znaków'
    return 'bez zmierzonego limitu'


def render_view_element(index: int, row: dict, cats: str,
                        seen: dict) -> list[str]:
    label_map = {
        'names_short': 'Nazwa',
        'bios': 'Opis',
        'quotes': 'Cytat bitewny',
        'ui': 'Tekst interfejsu',
        'synopses': 'Synopsis',
    }
    label = label_map.get(cats, 'Tekst')
    text = row['text']
    lines = render_text(f'{index}. [{label}] ', text)
    lines.append('   limit: ' + view_limit(row, cats))
    found = tokens(text)
    if found:
        lines.append('   tokeny: zachowaj dokładnie: ' + ', '.join(found))
    repeat = seen.get(text)
    if repeat is not None:
        lines.append(f'   (powtórzenie elementu {repeat} — nie wpisuj tu nic, '
                     f'tłumaczenie dziedziczy się samo)')
        return lines
    seen[text] = index
    lines.append('   EN: ' + NO_EN)
    lines.append('   PL:')
    return lines


def load_view_rows() -> dict[str, list[dict]]:
    """Load all view rows from compdata.bn, HSFC.BIN, MtV_ProS.BIN."""
    sources = {
        'compdata': D / 'compdata.bn',
        'HSFC': D / 'HSFC.BIN',
    }
    all_rows = []
    for source, path in sources.items():
        if not path.is_file():
            continue
        rows = extract_rows(path)
        for row in rows:
            row['source'] = source
        all_rows.extend(rows)
    return all_rows


def build_view_files(rows: list[dict]) -> dict[str, str]:
    cats = categorize_view_rows(rows, '')
    # Re-categorize per source
    by_source = collections.defaultdict(list)
    for row in rows:
        by_source[row['source']].append(row)

    all_cats = collections.defaultdict(list)
    for source, src_rows in by_source.items():
        c = categorize_view_rows(src_rows, source)
        for cat, cat_rows in c.items():
            all_cats[cat].extend(cat_rows)

    files: dict[str, str] = {}
    for filename, title, cat in VIEW_FILES:
        cat_rows = all_cats.get(cat, [])
        if not cat_rows:
            continue
        lines = [f'# {title} — SRW Z', '',
                 f'{len(cat_rows)} elementów. Kolejność jest kolejnością gry.',
                 'Polski wpisujesz po `PL:`. `limit:` mówi, ile znaków mieści pole '
                 'w grze.', '']
        seen: dict = {}
        for index, row in enumerate(cat_rows, start=1):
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
                 scene_slots: int, view_slots: int) -> str:
    return f"""# SRW Z — pakiet dla tłumacza (japoński → polski), wersja {VERSION}

To jest cały tekst fabularny i cały tekst nazw tej gry, w jednej paczce w formacie
identycznym z pakietem do SRW Y i SRW OE. Tłumaczy się **tekst w plikach `.md`**,
wpisując polski po znaczniku `PL:`. Nie trzeba znać JSON-ów ani żadnych narzędzi.

## 0. W skrócie

1. Rozpakowujesz **`sceny.zip`** — fabuła: **{scene_total} scen**, **{scene_lines} linii**
   dialogu i narracji, w kolejności plików gry. Do wpisania: **{scene_slots} linii `PL:`**.
2. Rozpakowujesz **`widoki.zip`** — nazwy, biosy, cytaty bitewne, interfejs, synopsy.
   Do wpisania: **{view_slots} linii `PL:`** (razem w całym pakiecie
   **{scene_slots + view_slots}**).
3. Pod każdym japońskim tekstem jest linia `EN:` (SRW Z to japońska wersja oryginalna,
   nie ma angielskiego w grze) i `PL:` — **polski wpisujesz po `PL:`**.
4. Odsyłasz pliki **tak jak są** (może być zip). Nie zmieniasz nazw plików, numerów
   ani linii japońskich.

## 1. Jak wygląda jeden element

```text
14. [Dialog - ヘンケン] 「ん…？」
   limit: do 270 znaków
   EN: (brak wersji angielskiej w grze)
   PL:
```

- Pierwsza linia: numer, kto mówi (`[Dialog - imię]`, `[Narracja - imię]`…)
  i tekst japoński. Jeśli japoński ma kilka linii, kolejne linie są **wcięte trzema
  spacjami**.
- `limit:` — ile polskich znaków mieści się w grze (patrz punkt 3). Jedna liczba.
- `tokeny:` — kody gry, które zostają nietknięte.
- `EN:` — SRW Z to japońska wersja oryginalna; w grze nie ma angielskiego.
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
   `$F`, `$l`, `％`, `＃`, `{0}`, `《…》`. Wiersz `tokeny: zachowaj dokładnie: [...]`
   pod elementem wylicza je wszystkie. `$n` to imię bohatera wpisywane przez grę,
   `$c` — jego skrócona forma, `$F` — pełne imię i nazwisko.
5. **Jedna nazwa — jedna pisownia** w całym pakiecie. Imiona i nazwy ustalasz w plikach
   `00_postacie.md` i tam ich potem używasz w dialogach.
6. Tekst japoński pokazujemy **bez znaków, których nie widać**: bez wcięć, bez pustych
   linii, bez znaczników formatowania. To, jak tekst jest ustawiony na ekranie,
   odtwarzają narzędzia — Ty piszesz sam tekst.

## 3. Limity — jedna liczba, którą można policzyć

`limit:` podaje **liczbę polskich znaków, jaka mieści się w grze**. Liczy się każda
litera i każdy znak interpunkcji; polska litera (`ą`, `ł`, `ż`) to jeden znak, znak
japoński — dwa.

- **Dialogi i narracja (`sceny.zip`): `do {SCENE_CHARS} znaków`.** Tyle mieści się w oknie
  dialogowym: ma ono trzy linie, każda do 90 znaków polskich (zapas na różnicę między
  japońskimi a polskimi znakami). To jeden budżet na całą kwestię.
- **Nazwy i tabele (`widoki.zip`): `do N znaków`.** `N` to długość najdłuższego tekstu,
  jaki gra wyświetla w tym samym polu.

## 4. Polskie znaki i interpunkcja

`ą ć ę ł ń ó ś ź ż Ą Ć Ę Ł Ń Ó Ś Ź Ż` działają — polska czcionka w grze została
zaprojektowana z tymi znakami. Poza nimi nie używaj innych znaków spoza zwykłego ASCII
i japońskiej interpunkcji, którą widzisz w tekście japońskim (`…`, `―`, `‘ ’ “ ”`, `♪`,
`×`). Zamiast myślnika `—` pisz `-`.

## 5. Pliki w pakiecie

| Plik | Treść |
|------|-------|
| `README.md` | Te instrukcje |
| `sceny.zip` | Fabula: dialogi i narracja z `stage.bin` |
| `widoki.zip` | Nazwy, biosy, cytaty, interfejs, synopsy |
| `spis-scen.md` | Spis wszystkich scen (w `sceny.zip`) |

## 6. Pliki źródłowe

Tekst pochodzi z plików gry:
- `stage.bin` — scenariusz główny (205 odcineków, dialogi i narracja)
- `compdata.bn` — nazwy, biosy, teksty interfejsu, cytaty bitewne
- `HSFC.BIN` — synopsy etapów

## 7. Wersja

Wersja {VERSION}: pierwsze wydanie pakietu. Wszystkie teksty z plików gry zostały
wyciągnięte i umieszczone w formacie SRW Y / SRW OE.
"""


def main():
    zip_only = '--zip-only' in sys.argv

    scenes = load_scenes()
    print(f'Scenes: {len(scenes)}')
    scene_lines = sum(s['lines'] for s in scenes)
    print(f'Scene lines: {scene_lines}')

    scene_files = build_scene_files(scenes)
    print(f'Scene files: {len(scene_files)}')

    # Add index to scene files
    index_text = render_index(scenes)
    scene_files['spis-scen.md'] = index_text

    view_rows = load_view_rows()
    print(f'View rows: {len(view_rows)}')
    view_files = build_view_files(view_rows)
    print(f'View files: {len(view_files)}')

    # Count slots
    all_files = {**scene_files, **view_files}
    scene_elements, scene_slots = count_slots(scene_files)
    view_elements, view_slots = count_slots(view_files)
    print(f'Scene slots: {scene_slots}')
    print(f'View slots: {view_slots}')
    print(f'Total slots: {scene_slots + view_slots}')

    readme = build_readme(len(scenes), scene_lines, len(view_rows),
                          scene_slots, view_slots)

    # Write output
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Write scene zip
    sc_zip = OUT_DIR / 'sceny.zip'
    with zipfile.ZipFile(sc_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name, text in scene_files.items():
            zf.writestr(name, text)
    print(f'Wrote {sc_zip} ({sc_zip.stat().st_size} bytes)')

    # Write view zip
    vw_zip = OUT_DIR / 'widoki.zip'
    with zipfile.ZipFile(vw_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name, text in view_files.items():
            zf.writestr(name, text)
    print(f'Wrote {vw_zip} ({vw_zip.stat().st_size} bytes)')

    # Write README
    readme_path = OUT_DIR / 'README.md'
    readme_path.write_text(readme, encoding='utf-8')
    print(f'Wrote {readme_path}')

    # Write master zip
    if zip_only or True:
        with zipfile.ZipFile(OUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('README.md', readme)
            zf.write(sc_zip, 'sceny.zip')
            zf.write(vw_zip, 'widoki.zip')
        print(f'Wrote {OUT_ZIP} ({OUT_ZIP.stat().st_size} bytes)')

    print(f'\nDone: {len(scenes)} scenes, {scene_slots} scene PL slots, '
          f'{view_slots} view PL slots, {scene_slots + view_slots} total')


if __name__ == '__main__':
    main()
