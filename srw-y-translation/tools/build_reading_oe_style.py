#!/usr/bin/env python3
"""AKTUALNY układ wydań do czytania: jeden plik scenariusza + deployment.

Readable OE-style Y episodes and per-mission deployments from a validated PL plan."""
from __future__ import annotations
import argparse
import collections
from decimal import Decimal, InvalidOperation
import json
import re
import unicodedata
from pathlib import Path

from build_reading_y import Reader, archive_bytes, jsonl, md, suffix
from build_translator_package import row_gender
from pl_import import source_fingerprints, verify_sources


HERE = Path(__file__).resolve().parent.parent
#: Hand classification of the game's word dictionary (`dic_text_word`), see `method`.
WORD_KINDS_FILE = HERE / 'data' / 'dictionary_word_kinds.json'


def choice(reader, mission):
    """An exclusive mission flag overrides incidental lines of the other hero."""
    conditions = {x.get('paramString') for x in mission.get('missionOpenCond', [])
                  if x.get('condType') == 'Flag'}
    if 'M000B_FHERO' in conditions and 'M000A_MHERO' not in conditions:
        return 'F'
    if 'M000A_MHERO' in conditions and 'M000B_FHERO' not in conditions:
        return 'M'
    return reader.protagonist_for_assets(reader.mission_assets(mission))


def cleaned(text, first='Cross', full='Cross Tsukinowa'):
    """Remove UI markup and line wraps; no new translation or source-language fallback."""
    text = str(text).replace('$kwb', '').replace('$kwe', '')
    text = text.replace('$F', full).replace('$n', first).replace('$c', first)
    # Double newlines remain paragraph boundaries; single newlines are screen wraps.
    text = re.sub(r'[ \t]*\n[ \t]*\n[ \t]*', '\n\n', text)
    text = '\n\n'.join(re.sub(r'\s+', ' ', part).strip() for part in text.split('\n\n'))
    return text.strip()


def dialogue(text, first="Cross", full="Cross Tsukinowa"):
    # The owner reads paragraphs inside a bubble as double breaks; one \n is
    # enough (2026-11-08). Screen wraps were already collapsed by cleaned().
    text = cleaned(text, first, full).replace('\n\n', '\n')
    if len(text) >= 2 and text[0] == '「' and text[-1] == '」':
        return md(text[1:-1])
    if len(text) >= 2 and text[0] == '（' and text[-1] == '）':
        return '*(' + md(text[1:-1]) + ')*'
    return md(text)


def scene_rows(reader, mission):
    selected = choice(reader, mission)
    result = []
    for comp in mission['composition']:
        for field in ('sdemo_file', 'dlgev_file'):
            name = comp.get(field)
            if not name:
                continue
            asset = name if name.endswith('.lua') else name + '.lua'
            rows = [r for r in reader._scenes_by_file.get(asset, []) if r.get('jp')]
            if not rows:
                continue
            # Check the whole file before choosing a gender, including omitted lines.
            ordered = reader.ordered_rows(asset, rows)
            result.append((field, asset, [r for r in ordered if row_gender(r, reader._gender_tables) in (None, selected)]))
    return result


_AKURASU_CACHE = None


def akurasu_entries():
    """Kody misji z wiki Akurasu: znormalizowany tytuł EN → kod (np. '1-2A').

    `data/akurasu_missions_list.txt` dostarczył właściciel (Dysk, 2026-11-19);
    plik jest w repozytorium, bo z niego odtwarza się wydanie. Wiki nie listuje
    samouczków, bonusów zakupowych ani prologu — tym misjom `mission_prefix`
    nadaje etykietę z numerem danych gry zamiast zmyślać kod.
    """
    global _AKURASU_CACHE
    if _AKURASU_CACHE is not None:
        return _AKURASU_CACHE
    path = HERE / 'data' / 'akurasu_missions_list.txt'
    if not path.exists():
        raise FileNotFoundError(f'brak {path} — numeracja wydania poza PL1/PL2 wymaga wiki Akurasu')
    entries = {}
    for line in path.read_text(encoding='utf8').splitlines():
        if not re.match(r'^(Main Mission|Side Mission|DLC-|Relic of \w+ Mission)', line):
            continue
        match = re.match(r'^(.*?) \(([^)]*)\)\s*:?\s+(.*?)(?:\t.*)?$', line)
        if not match:
            raise ValueError(f'akurasu: nieznany format wiersza: {line!r}')
        # Wiki rozdziela Main i Side tym samym numerem (np. Main 2-2 i
        # Side 2-2 obie w tym wydaniu) — prefiks nagłówka musi rozróżnić.
        if match.group(1).startswith('Side Mission'):
            prefix = f'Misja poboczna {match.group(1).removeprefix("Side Mission ")}'
        elif match.group(1).startswith('Main Mission'):
            prefix = f'Misja {match.group(1).removeprefix("Main Mission ")}'
        else:
            prefix = f'Misja {match.group(1)}'
        title_en = match.group(3).strip().lower().rstrip('.')
        if entries.setdefault(title_en, prefix) != prefix:
            raise ValueError(f'akurasu: powtórzony tytuł EN bez jednoznacznego kodu: {title_en!r}')
    if not entries:
        raise ValueError('akurasu: brak wierszy misji w pliku')
    _AKURASU_CACHE = entries
    return entries


def raw_mission_title(reader, mission):
    """Wiersz `mission_title` (jp/en) bez tłumaczenia — do dopasowania z wiki."""
    if mission.get('collection') == 'MissionData' and mission.get('id') == 'm0010_0100410':
        # Ten wyjątek wiąże dokładnie ten sam wiersz co mission_title() niżej.
        row = reader.rows.get(('table', 'mission_title', '00eddfb7:a0e0b009'))
        if row and row.get('jp') == 'キャンベル星人の謎' and row.get('en') == 'The Campbellian Enigma':
            return row
        raise ValueError('mission 10 title reference no longer matches source')
    keyname = mission.get('title')
    if not keyname:
        return None
    for tail in dict.fromkeys((suffix(mission['collection']), '')):
        owner = 'mission_title' + tail
        key = reader.graph.get('shared', {}).get(owner, {}).get(keyname)
        if key is not None:
            row = reader.rows.get(('table', owner, key))
            if row is not None:
                return row
    return None


def _loose(text: str) -> str:
    """Klucz do dopasowania podobnych tytułów: bez wielkości liter, apostrofów i interpunkcji."""
    return re.sub(r'[^a-z0-9]', '', re.sub(r"['’]s\b", '', text.lower()))


def akurasu_code(title_en: str) -> str | None:
    """Kod z wiki Akurasu dla tytułu EN: dokładny, a gdy go brak — podobny (apostrof, znaki).

    Podobny to taki, którego klucz `_loose` jest identyczny i jednoznaczny (jeden kod).
    Inne różnice nazwy nie są dopasowywane.
    """
    entries = akurasu_entries()
    key = title_en.strip().lower().rstrip('.')
    if key in entries:
        return entries[key]
    loose = _loose(key)
    hits = {code for name, code in entries.items() if _loose(name) == loose}
    return hits.pop() if len(hits) == 1 else None


def mission_head(prefix, title):
    """Nagłówek misji: „kod: nazwa”, a bez kodu sama nazwa."""
    return title if prefix is None else f'{prefix}: {title}'


def mission_prefix(reader, mission, number):
    """Nagłówek misji bez nazwy gry: kod wiki Akurasu albo etykieta danych gry.

    Poza wiki (prolog nie wchodzi tędy — ma własny nagłówek): samouczki
    900–939 → „Samouczek N”, bonusy 951–965 → „Bonus N”. Błąd dla misji
    głównej bez kodu — numeracja Akurasu ma być kompletna, nie zgadywana.
    """
    if number >= 951:
        return f'Bonus {number}'
    if number >= 900:
        return f'Samouczek {number}'
    row = raw_mission_title(reader, mission)
    title_en = (row or {}).get('en')
    # Brak kodu: None — nagłówek ma samą nazwę z tłumaczenia (właściciel, 2026-12-25).
    return akurasu_code(title_en) if title_en else None


def mission_title(reader, mission):
    # v8's mission map joined this one title by the unique Japanese mission
    # name, while the MissionData title key itself is absent from Shared Data.
    # Bind the narrow exception to the exact original row, never fuzzy names.
    if mission.get('collection') == 'MissionData' and mission.get('id') == 'm0010_0100410':
        key = ('table', 'mission_title', '00eddfb7:a0e0b009')
        source = reader.rows.get(key)
        if (source and source.get('jp') == 'キャンベル星人の謎'
                and source.get('en') == 'The Campbellian Enigma'):
            return reader.text(*key)
        raise ValueError('mission 10 title reference no longer matches source')
    return reader.localized('mission_title', mission.get('title'), mission['collection'])


def block_phase(phases, asset, table):
    """Graph-derived phase of a dialogue table, when the archive proves it."""
    if not phases:
        return None
    return phases.get(asset, {}).get(str(table))


def episode(reader, mission, number, *, edition='PL1', phases=None, label=None, heading=None,
            alternatives=None, chains=None):
    # `heading` nadaje własny nagłówek (sceny bez wpisu misji, docs/MISJE_Y.md);
    # wtedy `number` może być None i tytuł misji nie jest w ogóle odczytywany.
    title = None if heading is not None else cleaned(mission_title(reader, mission))
    # `edition` wybiera układ i zasady; `label` tylko nazywa zwrotkę w tekście,
    # dzięki czemu wydanie PL8 nie podaje się za PL2.
    label = label or edition
    # Poza PL1/PL2: numeracja wiki Akurasu i bez nazwy gry w nagłówkach
    # (właściciel, 2026-11-19); PL1/PL2 zostają bajt w bajt.
    wiki_active = label not in ('PL1', 'PL2')
    subtitle = ('Pierwsza zwrotka PL1 (v5)' if edition == 'PL1'
                else 'Druga zwrotka PL2' if label == 'PL2' else f'Zwrotka {label}')
    if heading is not None:
        head = heading
    elif number == 0:
        head = 'Prolog'
    else:
        prefix = mission_prefix(reader, mission, number) if wiki_active else f'Misja {number}'
        head = mission_head(prefix, md(title))
    chunks = [('header', '\n\n'.join([
        (f'# {head}' if wiki_active else f'# Super Robot Wars Y — {head}'),
        f'*Polski scenariusz do czytania · {subtitle}*',
        ('**Uwaga dla czytelnika:** Sceny i dialogi sytuacyjne zebrano według plików źródłowych. '
         'Sceny zachowują kolejność źródłową, a w każdej serii wymian graf scenariusza '
         'odsuwa na koniec te, które gra uruchamia po oczyszczeniu pola. '
         'Warunki wejścia pozostałych wymian pozostają niepotwierdzone i alternatywne '
         'wersje nie muszą następować po sobie.' if phases else
         '**Uwaga dla czytelnika:** Sceny i dialogi sytuacyjne zebrano według plików źródłowych. '
         'Kolejność wywołań, warunki i momenty wejścia nie są w pełni potwierdzone. '
         'Alternatywne wersje nie muszą następować po sobie.'),
        '---']), None)]
    if number in (1, 2):
        chunks.append(('note', alternatives
                       or 'Misje 1 i 2 to alternatywne warianty początku dla różnych protagonistów.',
                       None))
    groups = scene_rows(reader, mission)
    first, full = (("Forte", "Forte Tsukinowa") if choice(reader, mission) == "F" else ("Cross", "Cross Tsukinowa"))
    count = 0
    # Interleave intact event blocks from the two files of each composition by
    # their source string numbers. Inside each uninterrupted run of exchanges the
    # graph phase decides: map-start chatter first, conditional events next, the
    # stage-clear block last, so the closing exchange sits directly before the
    # story scene it introduces and is not spliced into the battle chatter.
    by_composition = collections.OrderedDict()
    for group in groups:
        base = re.sub(r'_(?:sdemo|dlgev)\.lua$', '', group[1])
        by_composition.setdefault(base, []).append(group)
    for pair in by_composition.values():
        blocks = []
        for field, asset, rows in pair:
            current = []
            previous = object()
            for row in rows:
                if current and row.get('table') != previous:
                    blocks.append((field, asset, current))
                    current = []
                current.append(row)
                previous = row.get('table')
            if current:
                blocks.append((field, asset, current))
        def source_number(block):
            try:
                return min(Decimal(str(row['string_id'])) for row in block[2])
            except (InvalidOperation, KeyError):
                raise ValueError('cannot group non-numeric source string IDs')
        blocks.sort(key=source_number)
        if phases:
            # Only the order inside one run of exchanges is edited; scenes keep
            # their source place, and exchanges of unknown phase keep source order.
            rank = {'start': 0, 'clear': 2}
            ordered, run = [], []
            # Właściciel (2026-11-19, misja 1-3A): udowodniony łańcuch z grafu
            # (faza + kotwica + pozycja) trzyma ciąg scenariuszowy razem i w
            # kolejności grafu; reszta bez zmian. Poza PL1/PL2 — one zostają
            # bajt w bajt.
            chain_active = wiki_active and bool(chains)

            def block_key(block):
                table = block[2][0].get('table')
                info = chains.get(block[1], {}).get(str(table)) if chain_active else None
                if info is not None:
                    return (rank.get(info['phase'], 1), Decimal(info['anchor']),
                            info['position'], source_number(block))
                return (rank.get(block_phase(phases, block[1], table), 1),
                        source_number(block), 0, source_number(block))

            def flush():
                run.sort(key=block_key)
                ordered.extend(run)
                run.clear()

            for block in blocks:
                if block[0] == 'dlgev_file':
                    run.append(block)
                else:
                    flush()
                    ordered.append(block)
            flush()
            blocks = ordered
        # Wymiany sytuacyjne (dlgev — dialogi toczone na mapie taktycznej)
        # dostają nagłówek „Mapa taktyczna” przy każdym wejściu z sekcji
        # lokacyjnej; sceny w lokacjach zaczynają się od wiersza-place.
        # Poza PL1/PL2 (właściciel, 2026-11-19).
        map_active = label not in ('PL1', 'PL2')
        zone = 'location'
        for field, asset, rows in blocks:
            if map_active and field == 'dlgev_file' and zone != 'map':
                chunks.append(('place', '### Mapa taktyczna', None))
                zone = 'map'
            for row in rows:
                key = row['id'].rsplit(':', 1)[1]
                value = reader.text('scene', asset, key)
                count += 1
                if not row.get('speaker_jp'):
                    chunks.append(('place', '### ' + md(cleaned(value, first, full)), None))
                    zone = 'location'
                    continue
                who = cleaned(reader.speaker(row), first, full)
                line = f'**{md(who)}:** {dialogue(value, first, full)}'
                # One source dialogue table is one block: its lines follow each
                # other on single newlines, and a blank line separates it from
                # the next table (owner format, 2026-11-08).
                block = (asset, str(row.get('table')))
                if field == 'dlgev_file':
                    chunks.append(('sit', line, block))
                else:
                    chunks.append(('story', line, block))
    body = []
    previous, previous_block = None, None
    for kind, text, block in chunks:
        if body:
            same = kind == previous and kind in ('story', 'sit') and block == previous_block
            body.append('\n' if same else '\n\n')
        body.append(text)
        previous, previous_block = kind, block
    origin = ('z zaakceptowanej pierwszej zwrotki PL1 i 22 korekt v5' if edition == 'PL1'
              else f'ze zwrotki {label} i zweryfikowanych korekt patchera {label}')
    tail = '\n\n'.join(['---', '## Uwagi redakcyjne', '\n'.join([
            f'- Tekst pochodzi {origin}; '
            'nie dopisywano tłumaczeń. Techniczne zawijanie połączono w akapity, usunięto znaczniki gry.',
            '- `$n` i `$c` oddano jako domyślne imię bohatera, `$F` jako imię i nazwisko; '
            'w misji bohaterki odpowiednio Forte i Forte Tsukinowa.',
            ('- Bloki z obu plików sceny przeplatano według numerów tekstu, bez zmiany kolejności linii '
             'w bloku. W każdej serii wymian graf scenariusza rozstrzyga kolejność: rozmowy startowe, '
             'potem zdarzeniowe, a blok oczyszczenia pola (StageClearUnit/MapClearUnit) na końcu serii. '
             'To układ redakcyjny, nie dowód chronologii zdarzeń. Wariant przeciwny i cytaty bitewne '
             'spoza scen pominięto.'
             if phases else
             '- Bloki z obu plików sceny przeplatano według numerów tekstu, bez zmiany kolejności linii '
             'w bloku. To układ redakcyjny, nie dowód chronologii zdarzeń; wariant przeciwny i cytaty '
             'bitewne spoza scen pominięto.'),
            f'- Wybrany wariant: {"bohaterka" if choice(reader, mission) == "F" else "bohater"}; '
            f'liczba zachowanych wierszy: {count}.'])])
    return ''.join(body) + '\n\n' + tail + '\n', count


def resolved_ids(row, assignments, kind):
    base, ref = row.get(kind + 'BasisID'), row.get(kind + 'ReferenceId')
    if base:
        return [base]
    return sorted(assignments[kind].get(ref, set())) if ref else []


#: The game's own hero-branch flags: value 1 is the male hero's lineup, 0 the female
#: one. The owner reads a single playthrough (Cross, male), so the other branch's
#: placements are left out of the compact edition (2026-11-23).
HERO_FLAGS = ('M000A_MHERO', 'M000B_FHERO')


def hero_placement(row, hero):
    """Is this placement part of the given hero branch? Unknown flags never exclude."""
    if hero is None:
        return True
    for condition in row.get('flagCondition') or []:
        if condition.get('flagName') not in HERO_FLAGS:
            continue
        wanted = condition.get('flagValue')
        if wanted == 1 and hero != 'M':
            return False
        if wanted == 0 and hero != 'F':
            return False
    return True


def deployments_for_mission(reader, mission, *, alternatives=False, hero=None):
    """Resolve same-preset and same-mission registrations; retain explicit variants.

    A default reference can identify a base profile, but not the current upgraded
    form of a player unit. The cards are explicitly labelled as base profiles.

    ``hero`` ('M'/'F', or ``None`` for both branches) drops placements the game puts
    behind the other protagonist's flag.
    """
    result = collections.defaultdict(set)
    participants = {'robot': set(), 'pilot': set(), 'faces': set()}
    mission_assignments = {k: collections.defaultdict(set) for k in ('robot', 'pilot')}
    for comp in mission['composition']:
        preset = reader.graph['presets'].get(comp.get('preset')) or {}
        all_rows = ([r for group in preset.get('rpObjectRegisterDatas', []) for r in group.get('rpRegister', [])] +
                    [r for group in preset.get('enemyPlacementData', []) for r in group.get('enemyPlacement', [])])
        all_rows = [row for row in all_rows if hero_placement(row, hero)]
        for row in all_rows:
            for kind in mission_assignments:
                ref, base = row.get(kind + 'ReferenceId'), row.get(kind + 'BasisID')
                if ref and base:
                    mission_assignments[kind][ref].add(base)

    def resolve(row, assignments, kind):
        values = resolved_ids(row, assignments, kind)
        if row.get(kind + 'BasisID'):
            return values
        ref = row.get(kind + 'ReferenceId')
        if not values:
            values = sorted(mission_assignments[kind].get(ref, ())) if ref else []
        if values:
            # Multiple concrete assignments may be shown explicitly as alternatives,
            # never collapsed into a guessed single unit or pilot.
            names = {cleaned(name_for(reader, kind, value, mission['collection'])) for value in values}
            return values if alternatives or len(names) == 1 else []
        # The source record explicitly declares its default reference. Other
        # records with that same reference must agree on the displayed name;
        # this provides no proof of the current runtime variant or upgrades.
        field = 'listPilotBaseData' if kind == 'pilot' else 'listRobotBaseData'
        candidate = reader.definition(field, ref, mission['collection']) if ref else None
        if candidate and candidate.get('defaultReferenceId') == ref:
            candidates = []
            for definition_field, identity in reader.definitions:
                if definition_field == field:
                    item = reader.definition(field, identity, mission['collection'])
                    if item and item.get('defaultReferenceId') == ref:
                        candidates.append(identity)
            names = {cleaned(name_for(reader, kind, value, mission['collection'])) for value in candidates}
            if len(names) == 1:
                return [candidate['id']]
            # Keep every explicitly linked base variant visible; this still
            # cannot prove the current upgraded unit in the player's save.
            return sorted(candidates) if alternatives else []
        # A placement can name a character-level facial reference rather than
        # a pilot base record. Resolve only the name, never infer its stats.
        if kind == 'pilot' and ref:
            face = reader.definition('listFacialSettingData', ref, mission['collection'])
            if (face and face.get('defaultReferenceId') == ref
                    and (face.get('fullNameKey') or face.get('nameKey'))):
                return [ref]
        return []

    def remember_pilots(ids):
        for identity in ids:
            if reader.definition('listPilotBaseData', identity, mission['collection']):
                participants['pilot'].add(identity)
            else:
                participants['faces'].add(identity)

    def marker(row, kind):
        return '[Jednostka nieustalona]' if kind == 'robot' else '[Pilot nieustalony]'

    for comp in mission['composition']:
        preset = reader.graph['presets'].get(comp.get('preset'))
        if not preset:
            result['Brak presetu'].add(('[Brak danych rozstawienia]', '', (), ''))
            continue
        registrations = [row for grp in preset.get('rpObjectRegisterDatas', []) for row in grp.get('rpRegister', [])]
        enemy = [row for grp in preset.get('enemyPlacementData', []) for row in grp.get('enemyPlacement', [])]
        player = [row for grp in preset.get('playerPlacementData', []) for row in grp.get('playerPlacement', [])]
        if hero is not None:
            registrations = [row for row in registrations if hero_placement(row, hero)]
            enemy = [row for row in enemy if hero_placement(row, hero)]
            player = [row for row in player if hero_placement(row, hero)]
        assignments = {k: collections.defaultdict(set) for k in ('robot', 'pilot')}
        for row in registrations + enemy:
            for k in assignments:
                ref, base = row.get(k + 'ReferenceId'), row.get(k + 'BasisID')
                if ref and base:
                    assignments[k][ref].add(base)
        for reg in registrations:
            if reg.get('control') != 'Entry':
                continue
            robots = resolve(reg, assignments, 'robot')
            pilots = resolve(reg, assignments, 'pilot')
            participants['robot'].update(robots)
            remember_pilots(pilots)
            crews = set()
            for sub in reg.get('subpilotList', []):
                ids = resolve(sub, assignments, 'pilot')
                crews.update(ids)
                remember_pilots(ids)
                if not ids and sub.get('pilotReferenceId'):
                    crews.add('[Pilot wspierający nieustalony]')
            # Pilot-only registrations do not describe a deployed machine.
            if not robots:
                continue
            robot = ' / '.join(robots)
            pilot = (' / '.join(pilots) if pilots else
                     marker(reg, 'pilot') if reg.get('pilotReferenceId') or reg.get('pilotBasisID')
                     else '[Nie podano w rejestrze]')
            result['Rejestr jednostek'].add((robot, pilot, tuple(sorted(crews)), ''))
        for side, rows in (('Jednostki gracza', player), ('Pozostałe grupy', enemy)):
            for row in rows:
                robots = resolve(row, assignments, 'robot')
                pilots = resolve(row, assignments, 'pilot')
                participants['robot'].update(robots)
                remember_pilots(pilots)
                robot = ' / '.join(robots) if robots else marker(row, 'robot')
                pilot = ' / '.join(pilots) if pilots else marker(row, 'pilot')
                matches = [r for r in registrations if r.get('control') == 'Entry' and
                           r.get('robotReferenceId') == row.get('robotReferenceId') and
                           r.get('pilotReferenceId') == row.get('pilotReferenceId')]
                crews = set()
                for reg in matches:
                    for sub in reg.get('subpilotList', []):
                        subids = resolve(sub, assignments, 'pilot')
                        if not subids and sub.get('pilotReferenceId'):
                            crews.add('[Pilot wspierający nieustalony]')
                        crews.update(subids)
                        remember_pilots(subids)
                group = str(row.get('allyGroup') or '')
                result[side].add((robot, pilot, tuple(sorted(crews)), group))
    # Avoid duplicating a registry entry already represented by a placement;
    # an empty pilot on the registry row is not a missing deployed pilot.
    placements = result['Jednostki gracza'] | result['Pozostałe grupy']
    def represented(reg):
        robot, pilot, crew, _ = reg
        for placed_robot, placed_pilot, placed_crew, _ in placements:
            same_robot = bool(set(robot.split(' / ')) & set(placed_robot.split(' / ')))
            same_pilot = pilot in ('[Pilot nieustalony]', '[Nie podano w rejestrze]') or bool(
                set(pilot.split(' / ')) & set(placed_pilot.split(' / ')))
            if same_robot and same_pilot and set(crew).issubset(placed_crew):
                return True
        return False
    result['Rejestr jednostek'] = {r for r in result['Rejestr jednostek'] if not represented(r)}
    return result, participants


def display(value):
    """Readable plain Markdown without gratuitous backslash escapes."""
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('|', '&#124;')


def cell_width(value):
    return sum(0 if unicodedata.combining(ch) else 2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1 for ch in value)


def name_for(reader, kind, identity, scope):
    if identity.startswith('['):
        return identity
    field = 'listPilotBaseData' if kind == 'pilot' else 'listRobotBaseData'
    record = reader.definition(field, identity, scope)
    if not record and kind == 'pilot':
        face = reader.definition('listFacialSettingData', identity, scope)
        if face and (face.get('fullNameKey') or face.get('nameKey')):
            return reader.localized('pilot_name', face.get('fullNameKey') or face.get('nameKey'),
                                    scope, as_label=True)
    if not record:
        return '[Brak definicji postaci]' if kind == 'pilot' else '[Brak definicji jednostki]'
    return (reader.pilot_name(record, scope) if kind == 'pilot' else
            reader.localized('robot_name', record.get('displayNameKey'), scope, as_label=True))


def show_ids(reader, kind, value, scope):
    if value.startswith('['):
        return display(value)
    return ' lub '.join(dict.fromkeys(display(cleaned(name_for(reader, kind, part, scope))) for part in value.split(' / ')))



def word_kinds() -> dict:
    """JP headword -> ``postać``/``mech``; every other word-table entry is a term."""
    data = json.loads(WORD_KINDS_FILE.read_text(encoding='utf8'))
    if data.get('schema') != 1:
        raise ValueError('nieznany schemat klasyfikacji haseł słownika')
    kinds = {title: 'postać' for title in data.get('characters', {})}
    kinds.update({title: 'mech' for title in data.get('mechs', {})})
    return kinds


def dictionary_entries(reader, kind):
    """One entry per headword: its title row plus the body rows that belong to it.

    The word table stores a headword as `<name>_title` and its description as
    `<name>_00_0`; the series table (`name`) has no title rows at all — its rows
    are the description and the title comes from `ip_name`.
    """
    entries = []
    for text_id, items in reader.links['groups'].get(kind, {}).items():
        titles, bodies = [], {}
        for item in items:
            logical = str(item.get('logical') or '')
            if logical.endswith('_title'):
                titles.append(item)
            else:
                bodies.setdefault(logical.rsplit('_00_', 1)[0], []).append(item)
        if not titles:
            entries.append({'id': text_id, 'title': None, 'body': list(items)})
            continue
        for title in titles:
            base = str(title['logical'])[:-len('_title')]
            entries.append({'id': text_id, 'title': title, 'body': bodies.get(base, [])})
    return entries


def headword(reader, entry):
    """(Japanese title, Polish title); the Japanese one is the matching key."""
    if entry['title'] is None:
        return '', ''
    row = reader.rows.get(('table', entry['title']['table'], entry['title']['address'])) or {}
    return ((row.get('jp') or '').strip(),
            reader.text('table', entry['title']['table'], entry['title']['address']))


def quoted_rows(reader, items):
    """Polish paragraphs of one entry as quote lines; empty source rows are skipped."""
    out, rendered = [], set()
    for item in items:
        row = reader.rows.get(('table', item['table'], item['address']))
        if row is None or not (row.get('jp') or row.get('en')):
            continue
        key = ('table', item['table'], item['address'])
        text = reader.text(*key)
        if key in reader.missing:
            text = '[Brak polskiego opisu]'
        text = cleaned(text)
        if not text or text in rendered:
            continue
        rendered.add(text)
        out += [display(part) for part in text.split('\n\n')]
        out.append('')
    return out


def dialogue_jp(reader, mission):
    """Every Japanese dialogue row of the mission, in reading order."""
    return '\n'.join(row.get('jp') or ''
                     for _field, _asset, rows in scene_rows(reader, mission)
                     for row in rows)


def mission_terms(reader, mission, entries, kinds):
    """Word-dictionary headwords whose title occurs in this mission's dialogues."""
    text = dialogue_jp(reader, mission)
    if not text:
        return []
    found = []
    for entry in entries:
        title, _polish = headword(reader, entry)
        # One or two characters would match inside almost any line; and the
        # owner asked for terms only, so characters and mechs stay out.
        if len(title) < 2 or kinds.get(title):
            continue
        position = text.find(title)
        if position >= 0:
            found.append((position, title, entry))
    found.sort(key=lambda item: (item[0], item[1]))
    out, seen = [], set()
    for _position, title, entry in found:
        if title in seen:
            continue
        seen.add(title)
        out.append(entry)
    return out


def mission_series(reader, participants, story, scope):
    """Series ids (`ipnameId`) of the mechs and pilots present in the mission."""
    ids = []

    def add(value):
        if value and value not in ids:
            ids.append(value)

    for identity in sorted(participants.get('robot', ())):
        record = reader.definition('listRobotBaseData', identity, scope) or {}
        add(record.get('ipnameId'))
    for identity in sorted(participants.get('pilot', ())):
        record = reader.definition('listPilotBaseData', identity, scope) or {}
        face = reader.definition('listFacialSettingData',
                                 record.get('facialId') or identity, scope) or {}
        add(face.get('ipnameId') or record.get('ipnameId'))
    for identity in sorted(story):
        if str(identity).startswith('['):
            continue
        face = reader.definition('listFacialSettingData', identity, scope) or {}
        add(face.get('ipnameId'))
    return ids


#: Series descriptions live in this table; the encyclopedia's word keys
#: (`WDK_DYNZNN`) never reached the recovered dictionary index, so for a few series
#: the row has to be found from the table's own order (see `series_parts`).
SERIES_TABLE = 'dic_text_name'
SERIES_PARTS = 2


def series_titles(reader):
    """`id` → title record from `listIPTitleData`, base game and DLC."""
    titles = {}
    for (field, identity), entries in reader.definitions.items():
        if field != 'listIPTitleData':
            continue
        for _collection, row in entries:
            titles.setdefault(row['id'], row)
    return titles


def base_series_ids(reader):
    """Ids of the base game's series in the encyclopedia's own order."""
    rows = []
    for identity, entries in ((k[1], v) for k, v in reader.definitions.items() if k[0] == 'listIPTitleData'):
        for collection, row in entries:
            if collection == 'SystemBasicDatas':
                rows.append(row)
    # Only series the game itself marks as having an encyclopedia entry take a slot in
    # the description table; `onDictionaryExist: 0` series have no text at all.
    return [row['id'] for row in sorted(rows, key=lambda r: (r.get('sortNumber') or 0, r['id']))
            if row.get('onDictionaryExist')]


def series_parts(reader):
    """`id` → {part: (table, address)} for the series descriptions.

    Sixteen of the eighteen base series have a dictionary-index row; `DBOVA` (New
    Story of Dunbine) and `DYNZNN` (SSSS.DYNAZENON) do not, although the game marks
    both as having an encyclopedia entry (`onDictionaryExist: 1`). Their text is in
    `dic_text_name` all the same. The rows there follow the encyclopedia's series
    order and every series has two of them, which is what the sixteen indexed
    series show; so a run of unindexed rows between two indexed neighbours belongs
    to the series ordered between them. The assignment is therefore structural, and
    it is only made when the run length matches exactly (two rows per series).
    """
    indexed = {}
    for series, items in (reader.links.get('groups', {}).get('name') or {}).items():
        for item in items:
            if item['table'] != SERIES_TABLE:
                continue
            match = re.search(r'_00_(\d+)$', str(item.get('logical') or ''))
            indexed[(item['table'], item['address'])] = (series, int(match[1]) if match else 0)
    rows = sorted((int(row['index']), key[2]) for key, row in reader.rows.items()
                  if key[0] == 'table' and key[1] == SERIES_TABLE)
    parts, order = {}, base_series_ids(reader)
    rank = {series: position for position, series in enumerate(order)}
    for index, address in rows:
        known = indexed.get((SERIES_TABLE, address))
        if known:
            parts.setdefault(known[0], {})[known[1]] = (SERIES_TABLE, address)
    position = 0
    while position < len(rows):
        if indexed.get((SERIES_TABLE, rows[position][1])):
            position += 1
            continue
        end = position
        while end < len(rows) and not indexed.get((SERIES_TABLE, rows[end][1])):
            end += 1
        previous = indexed.get((SERIES_TABLE, rows[position - 1][1])) if position else None
        following = indexed.get((SERIES_TABLE, rows[end][1])) if end < len(rows) else None
        low = rank[previous[0]] + 1 if previous else 0
        high = rank[following[0]] if following else len(order)
        waiting = [series for series in order[low:high] if series not in parts]
        run = rows[position:end]
        if len(run) == SERIES_PARTS * len(waiting):
            for number, series in enumerate(waiting):
                for part in range(SERIES_PARTS):
                    parts.setdefault(series, {})[part] = (SERIES_TABLE, run[SERIES_PARTS * number + part][1])
        position = end
    return parts


def entry_body_parts(entry):
    """(first part, later parts) of a dictionary entry's description."""
    shown, deferred = [], []
    for base, parts in split_encyclopedia_parts(entry['body']).items():
        shown.append(parts[0])
        deferred += [parts[number] for number in sorted(parts) if number > 0]
    return shown, deferred


def dictionary_sections(reader, mission, participants, story, scope, terms, kinds, hidden=None,
                        titles=None, parts_map=None):
    """The two owner-requested blocks at the end of one mission (2026-11-08)."""
    out = ['#### Hasła encyklopedii w dialogach tej misji', '']
    hits = mission_terms(reader, mission, terms, kinds)
    if not hits:
        out += ['W dialogach tej misji nie ma haseł słownika innych niż postacie i mechy.', '']
    for entry in hits:
        _japanese, polish = headword(reader, entry)
        out += ['**' + display(polish) + '**', '']
        shown, deferred = entry_body_parts(entry)
        out += quoted_rows(reader, shown)
        if hidden is not None:
            for item in deferred:
                match = re.search(r'_00_(\d+)$', str(item.get('logical') or ''))
                hidden.append({'label': polish, 'what': 'hasło', 'item': item,
                               'entry': entry['id'], 'part': int(match[1]) if match else 0,
                               'series': None})
    out += ['#### Serie reprezentowane w misji', '']
    ids = mission_series(reader, participants, story, scope)
    if not ids:
        out += ['Brak potwierdzonego powiązania jednostek tej misji z serią w danych gry.', '']
    titles, parts_map = titles or {}, parts_map or {}
    for ipname in ids:
        title = reader.localized('ip_name', ipname, scope)
        out += ['**' + display(cleaned(title)) + '**', '']
        record = titles.get(ipname) or {}
        if record and record.get('onDictionaryExist') == 0:
            out += ['W grze ta seria nie ma hasła w Encyklopedii (`onDictionaryExist: 0`).', '']
            continue
        series_rows = parts_map.get(ipname) or {}
        if not series_rows:
            out += ['W odczytanych tabelach gry nie ma tekstu tego hasła.', '']
            continue
        first = sorted(series_rows)[0]
        table, address = series_rows[first]
        out += quoted_rows(reader, [{'table': table, 'address': address}])
        if hidden is not None:
            for part in sorted(series_rows)[1:]:
                table, address = series_rows[part]
                hidden.append({'label': cleaned(title), 'what': 'seria',
                               'item': {'table': table, 'address': address},
                               'entry': ipname, 'part': part, 'series': None})
    return out + ['---', '']


#: The game's own weapon-property labels and base descriptions. They sit in one
#: `system_text` block as name/description pairs; the indices are the block's own
#: order, read once from the shipped text (see `docs/CZYTANKI_PL2.md`).
WEAPON_TEXT_BLOCK = '00000019:'
WEAPON_ROWS = {'move': 92, 'beam': 94, 'counter': 96, 'barrier': 98, 'size': 100,
               'map': 79, 'friendly': 80}
DEBUFF_ROWS = (102, 104, 106, 108, 110, 112, 114, 116)


def series_title(reader, ipname, scope):
    """Polish title of the work a record belongs to, or an explicit gap."""
    if not ipname:
        return '[Brak powiązania z serią w danych gry]'
    return reader.localized('ip_name', ipname, scope, as_label=True)


def weapon_property_texts(reader):
    """Name/description pairs for weapon properties, straight from `system_text`."""
    rows = {}
    for key, row in reader.rows.items():
        if key[1] == 'system_text' and key[2].startswith(WEAPON_TEXT_BLOCK):
            rows[row.get('index')] = key

    def pair(index):
        key = rows.get(index)
        if key is None:
            return None
        name = cleaned(reader.text(*key))
        description = ''
        after = rows.get(index + 1)
        if after is not None:
            description = cleaned(reader.text(*after))
        return (name, description)

    texts = {role: pair(index) for role, index in WEAPON_ROWS.items()}
    texts['debuff'] = [pair(index) for index in DEBUFF_ROWS]
    return texts


def property_line(pair):
    """`**Name:** base description`, or the name alone when the game has no text."""
    if not pair:
        return None
    name, description = pair
    name = display(name).strip()
    if not name:
        return None
    description = display(description or '').strip()
    return f'**{name}:** {description}' if description else f'**{name}**'


def weapon_properties(weapon, texts):
    """The weapon's special property lines, in the order the game shows them.

    The owner's OE reading puts every property on its own continuation row of the
    weapons table (2026-11-09): a Markdown table row cannot hold a newline, and a
    `<br>` is shown literally by his reader.
    """
    lines = []
    for role, flag in (('move', 'onUseMoveAfter'), ('beam', None), ('counter', 'onCounter'),
                       ('barrier', 'onBarrierPenetration'), ('size', 'onIgnoreSize')):
        hit = weapon.get('powerType') == 1 if role == 'beam' else weapon.get(flag)
        if hit:
            line = property_line(texts.get(role))
            if line:
                lines.append(line)
    debuff = weapon.get('debuffType') or 0
    if 1 <= debuff <= len(texts.get('debuff') or []):
        line = property_line(texts['debuff'][debuff - 1])
        if line:
            lines.append(line)
    if weapon.get('mapwMatrix') or weapon.get('mapwFiringType') or weapon.get('mapwAnime'):
        lines.append(property_line(texts.get('map')) or '**Broń MAP**')
        if weapon.get('onMapwFriendlyFire'):
            lines.append(property_line(texts.get('friendly')) or '**Ochrona sojuszników**')
    return lines


def split_encyclopedia_parts(items):
    """One encyclopedia entry may carry several parts; only the first is unlocked.

    Parts are the `_00_<n>` suffix of the logical key; different base names in one
    entry are different forms of the same record, so each form keeps its own first
    part. Which event unlocks part 2 and later is not in the recovered data — the
    dictionary entry tables were never recovered — so those parts are collected and
    printed apart from the missions, never guessed into one.
    """
    bases = collections.OrderedDict()
    for item in items:
        logical = str(item.get('logical') or '')
        match = re.fullmatch(r'(.*)_00_(\d+)$', logical)
        base, part = (match[1], int(match[2])) if match else (logical, 0)
        bases.setdefault(base, {})[part] = item
    return bases


def unlocked_sections(reader, hidden):
    """Encyclopedia parts the owner has not unlocked in game: kept apart, never guessed."""
    out = ['## Teksty encyklopedii, których gra jeszcze nie pokazuje', '',
           'Wpisy encyklopedii — maszyn, postaci, serii i haseł ze słownika — mają kilka '
           'części. Właściciel potwierdził '
           '(2026-11-08), że w grze widzi tylko pierwszą: dalsze odsłania jakieś wydarzenie, '
           'a w odzyskanych danych gry **nie ma informacji, po którym** — tabele wpisów słownika '
           '(`RobotDictionaryEntryTable`, `PilotDictionaryEntryTable`) nigdy nie wróciły z kopii '
           'gry. Dlatego dalsze części nie są przypisane do żadnej misji: leżą tutaj, w jednym '
           'miejscu, gotowe do przeniesienia w odpowiednie miejsce, gdy będzie wiadomo, co je '
           'odblokowuje.', '']
    if not hidden:
        out += ['Brak takich tekstów w tym wydaniu.', '', '---', '']
        return out
    rendered = set()
    for row in hidden:
        item = row['item']
        key = ('table', item['table'], item['address'])
        source = reader.rows.get(key)
        if source is None or not (source.get('jp') or source.get('en')):
            continue
        text = reader.text(*key)
        text = '[Brak polskiego opisu]' if key in reader.missing else cleaned(text)
        if not text or (row['entry'], text) in rendered:
            continue
        rendered.add((row['entry'], text))
        # `_00_0` is the part the game shows from the start, so the stored index is
        # one below the number the owner sees.
        kinds = {'maszyna': 'opisu maszyny', 'postać': 'opisu postaci',
                 'seria': 'opisu serii', 'hasło': 'hasła'}
        note = f' — część {row["part"] + 1} ' + kinds.get(row.get('what'), 'opisu') \
            if row.get('part') else ' — dalsza część'
        out += [f'**{display(row["label"])}**{note}', '']
        if row.get('series'):
            title = series_title(reader, row['series'], row.get('scope') or '')
            out += [f'**Seria:** {display(cleaned(title))}', '']
        out += [display(text), '']
    out += ['---', '']
    return out


#: Names the builder prints when the data does not identify an entity. The owner
#: asked (2026-11-23) to stop listing such rows instead of marking them.
UNKNOWN_MARKERS = {'???', '[Brak definicji postaci]', '[Brak definicji jednostki]',
                   '[Jednostka nieustalona]', '[Pilot nieustalony]',
                   '[Nie podano w rejestrze]', '[Pilot wspierający nieustalony]',
                   '[Brak powiązania mówcy]', '[BRAK POWIĄZANIA MÓWCY]',
                   '[Brak definicji formy]'}


def is_unknown(name):
    """True when a name is a marker or a bracketed gap, not an entity."""
    text = str(name).strip()
    return not text or text in UNKNOWN_MARKERS or text.startswith('[')


def known_series(title):
    """A series title from the game, not the builder's ``[Brak …]`` marker."""
    text = str(title).strip()
    return bool(text) and not text.startswith('[')


def nonzero(value):
    if isinstance(value, bool) or value is None:
        return bool(value)
    try:
        return float(str(value).replace(',', '.')) != 0
    except (TypeError, ValueError):
        return bool(str(value).strip())


def wealth(value):
    """How much non-zero data a record carries; used to pick one data variant."""
    if isinstance(value, dict):
        return sum(wealth(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return sum(wealth(item) for item in value)
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value != 0)
    return int(bool(str(value).strip()))


def canonical_variants(reader, kind, identities, scope):
    """One identity per displayed name: the variant carrying the most data.

    Owner requirement (2026-11-23): never list the same character or machine as
    several data variants; show the fullest record instead, and drop entities the
    data does not name (``???``).
    """
    field = 'listPilotBaseData' if kind == 'pilot' else 'listRobotBaseData'
    groups = collections.defaultdict(list)
    for identity in identities:
        name = str(identity or '')
        if not name or name.startswith('['):
            continue
        shown = cleaned(name_for(reader, kind, identity, scope))
        if is_unknown(shown):
            continue
        groups[shown].append(identity)
    chosen, representatives = {}, []
    for shown in sorted(groups):
        ranked = sorted(groups[shown],
                        key=lambda ident: (-wealth(reader.definition(field, ident, scope) or {}), ident))
        best = ranked[0]
        representatives.append(best)
        for identity in groups[shown]:
            chosen[identity] = best
    return chosen, representatives


def first_dictionary(reader, kind, identities, seen, hidden=None, label='', series_id=None,
                     compact=False):
    """Base encyclopedia text of one record; later parts go to `hidden` instead.

    The owner asked (2026-11-08) to show only the part that the game shows from the
    start: later parts of the same entry belong to events he has not reached and the
    data does not say when they unlock, so they are not attached to a mission.

    ``compact`` (owner requirement, 2026-11-23) prints nothing when there is no text
    left to show — no placeholder, no gap marker; a repeated entry simply keeps its
    name and series.
    """
    link = next((link for ident in identities if ident and (link := reader.link_entry(kind, ident))), None)
    if not link:
        if compact:
            return []
        return ['**Encyklopedia:** gra nie zawiera osobnego opisu dla tego rekordu.', '']
    canonical = (kind, link['text_id'])
    if canonical in seen:
        if compact:
            return []
        return ['**Encyklopedia:** opis przy pierwszym wystąpieniu w tym dokumencie.', '']
    seen.add(canonical)
    table_names = {r['table'] for r in reader.table_rows}
    out = ['**Encyklopedia:**', '']
    rendered = set()
    table_unavailable = False
    items = reader.links['groups'][link['group']].get(link['text_id'], [])
    shown, deferred = [], []
    for base, parts in split_encyclopedia_parts(items).items():
        shown.append(parts[0])
        deferred += [parts[number] for number in sorted(parts) if number > 0]
    if hidden is not None:
        for item in deferred:
            part = re.search(r'_00_(\d+)$', str(item.get('logical') or ''))
            hidden.append({'label': label, 'what': 'maszyna' if kind == 'robot' else 'postać',
                           'item': item, 'entry': link['text_id'],
                           'part': int(part[1]) if part else 0, 'series': series_id})
    texts = []
    for item in shown:
        key = ('table', item['table'], item['address'])
        source = reader.rows.get(key)
        if source is None:
            # Shared Data may reserve a name with no localized row. Only omit it
            # if the corresponding source table was actually read.
            if item['table'] not in table_names:
                if not table_unavailable:
                    out += ['[Nie odczytano tabeli encyklopedii]', '']
                table_unavailable = True
            continue
        if not source.get('jp') and not source.get('en'):
            continue
        value = reader.text(*key)
        if key in reader.missing:
            text = '[Brak polskiego opisu]'
        else:
            text = cleaned(value)
        if text not in rendered:
            rendered.add(text)
            texts.append(text)
    if compact:
        # A compact entry never starts with an empty `**Encyklopedia:**` heading.
        out = ['**Encyklopedia:**', ''] if rendered else []
        if table_unavailable:
            out += ['[Nie odczytano tabeli encyklopedii]', '']
    for text in dedupe_prefix_paragraphs(texts):
        out += [display(text), '']
    if not rendered and not table_unavailable:
        if not compact:
            out += ['W odczytanych tabelach gry nie ma tekstu tego hasła.', '']
    return out


#: The owner reads the `.md` files in Notepad++ (`2026-11-09`): a table row wider than
#: this wraps in the editor and stops looking like a table, so long cells are split
#: into continuation rows instead of one long line.
TABLE_LINE_LIMIT = 120
RIGHT_ALIGNED = {'Miejsce', 'Moc bazowa', 'Trafienie', 'EN', 'Amunicja', 'Morale', 'Slot',
                 'Poz. nauki', 'Koszt SP', 'Wartość bazowa'}


def balanced_lines(text, limit):
    """Split `text` into the fewest lines that fit `limit`, breaking only at spaces."""
    if cell_width(text) <= limit or ' ' not in text:
        return [text]
    words = text.split(' ')
    for count in range(2, len(words) + 1):
        lines = _split_words(words, count, limit)
        if lines is not None:
            return lines
    return [text]


def _split_words(words, count, limit):
    """Even split into `count` lines, none wider than `limit`; `None` if impossible."""
    total = sum(len(word) + 1 for word in words) - 1
    target = total / count
    best = [[float('inf')] * (count + 1) for _ in range(len(words) + 1)]
    back = [[0] * (count + 1) for _ in range(len(words) + 1)]
    best[0][0] = 0.0
    for k in range(1, count + 1):
        for end in range(1, len(words) + 1):
            for start in range(end - 1, -1, -1):
                if best[start][k - 1] == float('inf'):
                    continue
                piece = ' '.join(words[start:end])
                if len(piece) > limit:
                    break
                cost = best[start][k - 1] + (len(piece) - target) ** 2
                if cost < best[end][k]:
                    best[end][k] = cost
                    back[end][k] = start
    if best[len(words)][count] == float('inf'):
        return None
    out, end, k = [], len(words), count
    while k:
        start = back[end][k]
        out.append(' '.join(words[start:end]))
        end, k = start, k - 1
    return list(reversed(out))


def pad_table(headers, data, right=None):
    """Pad cells, separator included, so the table looks like a table in a text editor."""
    right = RIGHT_ALIGNED if right is None else right
    widths = [max(3, *(cell_width(row[i]) for row in data)) for i in range(len(headers))]
    def line(row):
        cells = []
        for i, value in enumerate(row):
            padding = ' ' * (widths[i] - cell_width(value))
            cells.append((padding + value) if headers[i] in right else (value + padding))
        return '| ' + ' | '.join(cells) + ' |'
    out = [line(data[0]), '| ' + ' | '.join(
        '-' * (widths[i]-1) + ':' if headers[i] in right else '-' * widths[i]
        for i in range(len(headers))) + ' |']
    out += [line(row) for row in data[1:]]
    return out + ['']


def wrap_rows(headers, rows, wrap_columns=(), limit=TABLE_LINE_LIMIT):
    """Rows split so no row is wider than `limit`; continuation rows leave blanks.

    Only the listed columns are split. In a continuation row every other cell is
    empty, which keeps the columns aligned in a plain-text table (the owner reads
    these files in Notepad++).
    """
    if not wrap_columns:
        return [list(row) for row in rows]
    fixed = sum(
        max([cell_width(str(headers[i]))] + [cell_width(str(row[i])) for row in rows])
        for i in range(len(headers)) if i not in wrap_columns)
    available = max(40, limit - fixed - (3 * len(headers) + 1))
    out = []
    for row in rows:
        parts = {i: balanced_lines(str(row[i]), available) for i in wrap_columns}
        height = max(len(lines) for lines in parts.values())
        for index in range(height):
            line = []
            for i in range(len(headers)):
                if i in wrap_columns:
                    line.append(parts[i][index] if index < len(parts[i]) else '')
                else:
                    line.append(str(row[i]) if index == 0 else '')
            out.append(line)
    return out


def dedupe_prefix_paragraphs(texts):
    """Drop a paragraph that repeats the beginning of another one.

    Forte Tsukinowa's entry arrived twice: the full text and its first two sentences
    as a separate paragraph (`dic_text_pilot` holds both), so the reading edition
    printed the opening twice.
    """
    kept = []
    for text in texts:
        if any(other != text and other.startswith(text) for other in texts):
            continue
        if text not in kept:
            kept.append(text)
    return kept


def rows_table(headers, rows, wrap_columns=()):
    """Pad each Markdown column, including separator, for source-file readers."""
    def cell(value):
        # One line per cell: `<br>` is not rendered by the owner's reader, so a
        # multi-line cell (weapon properties) joins into a single line instead.
        return display(cleaned('—' if value is None else value))
    data = [[cell(x) for x in headers]] + [[cell(x) for x in row] for row in rows]
    if any(len(row) != len(headers) for row in data):
        raise ValueError('ragged table')
    if wrap_columns:
        data = [data[0]] + wrap_rows(headers, data[1:], wrap_columns)
    return pad_table(headers, data)


def ability_pair(reader, record, table, scope, identity='unknown'):
    if not record:
        return '[BRAK DEFINICJI ZDOLNOŚCI]', '[BRAK DEFINICJI ZDOLNOŚCI]'
    return (reader.localized(table, record.get('nameKey'), scope),
            reader.localized(table, record.get('descriptionKey'), scope))


def facial_dictionary_ids(reader, face_id, scope):
    """A default face is an alias only when both localized name keys agree."""
    face = reader.definition('listFacialSettingData', face_id, scope) or {}
    default = face.get('defaultReferenceId')
    canonical = reader.definition('listFacialSettingData', default, scope) if default else None
    same_names = canonical and all(face.get(k) and face.get(k) == canonical.get(k)
                                   for k in ('nameKey', 'fullNameKey'))
    return (face_id, default if same_names else None)


def pilot_card(reader, record, scope, seen, suffix='', hidden=None, compact=False):
    name = reader.pilot_name(record, scope)
    out = [f'#### {display(cleaned(name))}{suffix}', '']
    face = reader.definition('listFacialSettingData', record.get('facialId') or record['id'], scope) or {}
    series = cleaned(series_title(reader, face.get('ipnameId') or record.get('ipnameId'), scope))
    if not compact or known_series(series):
        out += [f'**Seria:** {display(series)}', '']
    identities = facial_dictionary_ids(reader, record.get('facialId', ''), scope)
    series_id = face.get('ipnameId') or record.get('ipnameId')
    out += first_dictionary(reader, 'pilot', (identities[0], record['id'], identities[1]), seen,
                            hidden=hidden, label=cleaned(name), series_id=series_id,
                            compact=compact)
    labels = {'melee': 'Walka wręcz', 'range': 'Strzelectwo', 'defend': 'Obrona',
              'skill': 'Technika', 'evade': 'Unik', 'hit': 'Celność', 'sp': 'SP'}
    values = record.get('parameters') or {}
    if not compact or any(nonzero(v) for v in values.values()):
        out += (rows_table(['Parametr', 'Wartość bazowa'], [(labels.get(k, k), v) for k, v in values.items()])
                if values else ['[BRAK PARAMETRÓW]', ''])
    skills = record.get('growSkills')
    if skills is None:
        skills = (reader.definition('listHavePilotSkillData', record['id'], scope) or {}).get('settings', [])
    data = []
    for i, slot in enumerate(skills, 1):
        ident = slot['skillId']
        name, desc = ability_pair(reader, reader.definition('listPilotSkillData', ident, scope), 'skill_active', scope, ident)
        if compact and is_unknown(name):
            continue
        data.append((i, name, ', '.join(map(str, slot.get('mastaryLevels', []))) or '—', desc))
    if data:
        out += ['**Umiejętności pilota:**', '']
        out += rows_table(['Slot', 'Umiejętność', 'Poz. nauki', 'Opis'], data, wrap_columns=(3,))
    elif not compact:
        out += ['**Umiejętności pilota:**', '', 'Brak umiejętności w danych rekordu.', '']
    spirits = record.get('growSpirits')
    if spirits is None:
        spirits = (reader.definition('listHaveSpiritCommandData', record['id'], scope) or {}).get('settings', [])
    data = []
    for i, slot in enumerate(spirits, 1):
        ident = slot['id']
        name, desc = ability_pair(reader, reader.definition('listSpiritCommandData', ident, scope), 'spirit_command', scope, ident)
        if compact and is_unknown(name):
            continue
        data.append((i, name, slot.get('mastaryLevel'), slot.get('cost'), desc))
    if data:
        out += ['**Komendy Ducha:**', '']
        out += rows_table(['Slot', 'Duch', 'Poz. nauki', 'Koszt SP', 'Efekt bazowy'], data,
                          wrap_columns=(4,))
    elif not compact:
        out += ['**Komendy Ducha:**', '', 'Brak rozkazów ducha w danych rekordu.', '']
    return out + ['---', '']


def robot_card(reader, record, scope, seen, suffix='', hidden=None, weapon_texts=None,
               compact=False):
    name = reader.localized('robot_name', record.get('displayNameKey'), scope, as_label=True)
    out = [f'## {display(cleaned(name))}{suffix}', '']
    series = cleaned(series_title(reader, record.get('ipnameId'), scope))
    if not compact or known_series(series):
        out += [f'**Seria:** {display(series)}', '']
    out += first_dictionary(reader, 'robot', (record['id'],), seen, hidden=hidden,
                            label=cleaned(name), series_id=record.get('ipnameId'),
                            compact=compact)
    labels = {'hp': 'HP', 'en': 'EN', 'armor': 'Pancerz', 'mobility': 'Mobilność', 'sight': 'Celność', 'weapon': 'Broń (pole danych)'}
    values = record.get('parameters') or {}
    if not compact or any(nonzero(v) for v in values.values()):
        out += (rows_table(['Parametr', 'Wartość bazowa'], [(labels.get(k, k), v) for k, v in values.items()])
                if values else ['[BRAK PARAMETRÓW]', ''])
    move, slots = record.get('movePower'), record.get('powerPartsSlotNumber')
    if not compact:
        out += [f'**Ruch:** {display(move if move is not None else "—")} · **Sloty części:** {display(slots if slots is not None else "—")}', '']
    else:
        parts = [f'**Ruch:** {display(move)}' if move is not None else '',
                 f'**Sloty części:** {display(slots)}' if slots is not None else '']
        parts = [part for part in parts if part]
        if parts:
            out += [' · '.join(parts), '']
    skills = record.get('skills')
    if skills is None:
        ids = (reader.definition('listHaveRobotSkillData', record['id'], scope) or {}).get('rskillIds', [])
        skills = [reader.definition('listRobotSkillData', i, scope) for i in ids]
    if skills:
        out += ['### Macierzyste zdolności maszyny', '']
    elif not compact:
        out += ['### Macierzyste zdolności maszyny', '', 'Brak zdolności w danych rekordu.', '']
    for skill in skills:
        name, desc = ability_pair(reader, skill, 'active_ability', scope)
        if compact and is_unknown(cleaned(name)):
            continue
        out += [f'- **{display(cleaned(name))}:** {display(cleaned(desc))}', '']
    weapon_texts = weapon_texts or {}
    weapons = []
    for w in record.get('weapons', []):
        wname = reader.localized('weapon_name', w.get('displayNameKey'), scope, as_label=True)
        if compact and is_unknown(cleaned(wname)):
            continue
        conditions = []
        if w.get('conditionDisplayFlag'):
            conditions.append('warunek fabularny')
        for key in ('conditionPilot', 'conditionBasisPilot'):
            if w.get(key):
                conditions.append('pilot: ' + cleaned(name_for(reader, 'pilot', w[key], scope)))
        if w.get('conditionSkillKey'):
            conditions.append('wymagana umiejętność')
        for key, label in (('onHidden', 'ukryta'), ('onCustomBonus', 'bonus modyfikacji'), ('onUpgradeBonus', 'bonus ulepszenia')):
            if w.get(key):
                conditions.append(label)
        lines = weapon_properties(w, weapon_texts) or ['—']
        weapons.append((w.get('slotNumber'), wname, w.get('power'),
                        str(w.get('rangeMin')) + '–' + str(w.get('rangeMax')),
                        w.get('sight'), w.get('costEn'), w.get('bullet'), w.get('conditionMorale'),
                        ', '.join(conditions) or '—', lines[0]))
        # OE layout: each further property sits on its own row, with the other
        # columns left empty, so the table stays readable in a plain Markdown file.
        for line in lines[1:]:
            weapons.append(('', '', '', '', '', '', '', '', '', line))
    if weapons:
        out += ['### Uzbrojenie i wymienione działania', '']
        out += rows_table(['Miejsce', 'Nazwa', 'Moc bazowa', 'Zasięg', 'Trafienie', 'EN', 'Amunicja',
                           'Morale', 'Warunek', 'Zdolności — opisy bazowe'], weapons)
    elif not compact:
        out += ['### Uzbrojenie i wymienione działania', '', 'Brak uzbrojenia w danych rekordu.', '']
    return out + ['---', '']


def story_characters(reader, mission):
    scope, characters = mission['collection'], {}
    for _, _, rows in scene_rows(reader, mission):
        for row in rows:
            if not row.get('speaker_jp'):
                continue
            pid = row.get('pid')
            if not pid:
                characters.setdefault('[BRAK POWIĄZANIA MÓWCY]', None)
                continue
            pilot = reader.definition('listPilotBaseData', pid, scope)
            facial = reader.definition('listFacialSettingData', pid, scope)
            if pilot:
                owner = pilot.get('facialId') or pid
                characters.setdefault(owner, {'name': reader.pilot_name(pilot, scope), 'pilot': pilot})
            elif facial:
                name = reader.localized('pilot_name', facial.get('fullNameKey') or facial.get('nameKey'), scope, as_label=True)
                characters.setdefault(facial['id'], {'name': name, 'pilot': None, 'facial': facial})
            else:
                characters.setdefault('[Brak powiązania mówcy]', None)
    return characters


FORM_PHRASES = {
    'transform': 'po transformacji',
    'map-space': 'forma przestrzenna',
    'map-land': 'forma lądowa',
    'awake': 'po przebudzeniu',
    'retrofit': 'wariant do wyboru',
    'united': 'po połączeniu',
}
FORM_HEADINGS = {
    'transform': 'forma po transformacji',
    'map-space': 'forma przestrzenna',
    'map-land': 'forma lądowa',
    'awake': 'forma po przebudzeniu',
    'retrofit': 'wariant do wyboru',
    'united': 'forma po połączeniu',
}


def unit_forms(reader, record, scope):
    """Wszystkie formy jednostki, które dane gry wiążą z jej rekordem.

    Gra zmienia jednostkę w inny rekord pięcioma mechanismami:
    `transformations` (cykl form z pilotami), `mapTransformation` (para
    ląd/przestrzeń), `awakes` z `afterRobotBasisId` (przebudzenie zmieniające
    rekord), `retrofits` (para konfiguracji wybieranych w bazie) i `uniteds`
    (forma po połączeniu). `armorPurges` pokrywają się z parami retrofitów,
    a `separateds` ma tylko wpis DUMMY — pomijamy. Zwraca słowniki z `id`
    rekordu formy, `note` (polska etykieta) i `pilot` (pilot formy z danych,
    jeśli rekord go podaje).
    """
    forms = []
    for tr in record.get('transformations') or []:
        for member in tr.get('members') or []:
            mid = member.get('robotBasisId')
            if not mid or mid == record['id']:
                continue
            pilot = member.get('pilotReferenceId')
            pilot_name = (display(cleaned(name_for(reader, 'pilot', pilot, scope)))
                          if pilot else '')
            forms.append({'kind': 'transform', 'id': mid,
                          'note': FORM_PHRASES['transform'], 'pilot': pilot_name})
    mt = record.get('mapTransformation') or {}
    pair = [x for x in (mt.get('landRobotBasisId'), mt.get('spaceRobotBasisId')) if x]
    for other in dict.fromkeys(pair):
        if other == record['id']:
            continue
        kind = 'map-space' if other == mt.get('spaceRobotBasisId') else 'map-land'
        forms.append({'kind': kind, 'id': other,
                      'note': FORM_PHRASES[kind], 'pilot': ''})
    for awake in record.get('awakes') or []:
        target = awake.get('afterRobotBasisId')
        if target and target != record['id']:
            forms.append({'kind': 'awake', 'id': target,
                          'note': FORM_PHRASES['awake'], 'pilot': ''})
    for retrofit in record.get('retrofits') or []:
        for other in retrofit.get('basisIds') or []:
            if other and other != record['id']:
                forms.append({'kind': 'retrofit', 'id': other,
                              'note': FORM_PHRASES['retrofit'], 'pilot': ''})
    for united in record.get('uniteds') or []:
        target = united.get('unitedBasisId')
        if target and target != record['id']:
            after = united.get('afterPilotBasisId')
            pilot_name = (display(cleaned(name_for(reader, 'pilot', after, scope)))
                          if after else '')
            forms.append({'kind': 'united', 'id': target,
                          'note': FORM_PHRASES['united'], 'pilot': pilot_name})
    unique, pairs = [], set()
    for form in forms:
        if (form['kind'], form['id']) not in pairs:
            pairs.add((form['kind'], form['id']))
            unique.append(form)
    return unique


def forms_annotation(reader, record, scope):
    """Adnotacja do listy jednostek: formy spoza presetów, po polsku."""
    if not record:
        return ''
    forms = unit_forms(reader, record, scope)
    if not forms:
        return ''

    def form_name(fid):
        found = reader.definition('listRobotBaseData', fid, scope)
        if not found:
            return f'[Brak definicji formy: {fid}]'
        return display(cleaned(reader.localized(
            'robot_name', found.get('displayNameKey'), scope, as_label=True)))

    by_kind = {}
    for form in forms:
        by_kind.setdefault(form['kind'], []).append(form)
    used, parts = set(), []
    for kind in FORM_PHRASES:
        items = [f for f in by_kind.get(kind, []) if f['id'] not in used]
        if not items:
            continue
        used.update(f['id'] for f in items)
        labels = []
        for form in items:
            label = form_name(form['id'])
            if form['pilot']:
                label += f' (pilot: {form["pilot"]})'
            labels.append(label)
        parts.append(FORM_PHRASES[kind] + ': ' + ', '.join(labels))
    return ' · '.join(parts)


def form_cards(reader, record, base_name, scope, seen, hidden, weapon_texts,
               exclude_ids, exclude_names, compact=False):
    """Karty form jednostki, których nie ma już na liście tej misji.

    `exclude_ids` (rejestr uczestników misji + formy już pokazane) i
    `exclude_names` (kind, nazwa) są modyfikowane na miejscu, żeby kolejne
    karty bazowe tej samej misji nie powtarzały form.
    """
    out = []
    for form in unit_forms(reader, record, scope):
        found = reader.definition('listRobotBaseData', form['id'], scope)
        if found:
            fname = display(cleaned(reader.localized(
                'robot_name', found.get('displayNameKey'), scope, as_label=True)))
        else:
            fname = f'[Brak definicji formy: {form["id"]}]'
        name_key = (form['kind'], fname)
        if form['id'] in exclude_ids or name_key in exclude_names:
            continue
        exclude_ids.add(form['id'])
        exclude_names.add(name_key)
        pilot_part = f' (pilot: {form["pilot"]})' if form['pilot'] else ''
        out += [f'**Forma jednostki:** {display(cleaned(base_name))} → {fname} — '
                f'{form["note"]}{pilot_part}', '']
        if found:
            out += robot_card(reader, found, scope, seen,
                              suffix=f' — {FORM_HEADINGS[form["kind"]]}',
                              hidden=hidden, weapon_texts=weapon_texts, compact=compact)
        else:
            out += ['[BRAK DEFINICJI FORMY]', '', '---', '']
    return out


def deployment_document(reader, missions, *, edition='PL1', numbers=None, label=None):
    seen = set()
    if numbers is None:
        numbers = list(range(1, len(missions) + 1))
    if len(numbers) != len(missions):
        raise ValueError('numeracja nie odpowiada misjom')
    label = label or edition
    forms_active = label not in ('PL1', 'PL2')
    wiki_active = label not in ('PL1', 'PL2')
    # The compact format (owner requirements, 2026-11-23): one hero's branch, one data
    # variant per name, no placeholders for missing data and no unnamed entities.
    # PL1/PL2 keep their published shape byte for byte.
    compact = label not in ('PL1', 'PL2')
    heroine_only = [mission_prefix(reader, mission, number) or cleaned(mission_title(reader, mission))
                    for number, mission in zip(numbers, missions)
                    if compact and choice(reader, mission) == 'F']
    intro = ('Zestawienie siedmiu misji pierwszej zwrotki PL1' if edition == 'PL1'
             else 'Zestawienie misji drugiej zwrotki PL2' if label == 'PL2'
             else f'Zestawienie misji zwrotki {label}')
    terms = dictionary_entries(reader, 'word')
    kinds = word_kinds()
    weapon_texts = weapon_property_texts(reader)
    titles, parts_map = series_titles(reader), series_parts(reader)
    hidden = []
    out = ['# Predefiniowane rozmieszczenia w misjach: mechy i jednostki bojowe', '',
           intro + ', na wzór czytanki SRW OE: '
           'listy jednostek oraz profile maszyn i postaci pod każdą misją. '
           'Pod każdą misją stoją też hasła encyklopedii gry z jej dialogów oraz '
           'serie reprezentowane przez jej jednostki (wymóg właściciela, 2026-11-08).', '',
           '## Zakres i zasady odczytu', '',
           '- **Warianty:** misje 1 i 2 są alternatywnymi początkami bohatera i bohaterki.',
           '- **Źródło:** presety powiązane z daną misją. Jednostki i załogi połączono wyłącznie '
           'po jawnych powiązaniach w presecie i pozostałych presetach tej samej misji.',
           '- **Parametry:** dla jednostek zachowanych przez gracza pokazano ich profile bazowe; '
           'ich faktyczny wariant i ulepszenia mogą się różnić.',
           *([] if compact else
             ['- **Warianty danych:** nazwy rozdzielone „lub” wskazują znane w danych '
              'możliwości dla tej referencji; nie dowodzą faktycznego wyboru ani nie '
              'wykluczają innych wariantów wynikających ze stanu gry.'] if edition == 'PL2' else []),
           '- **Strony:** pola gracza pokazano osobno. Kolory grup pochodzą z danych gry '
           'i same nie dowodzą, że dana grupa jest wroga.',
           '- **Rejestr jednostek:** osobno pokazano wpisy, których nie ma na liście rozstawienia; '
           'samo zarejestrowanie nie dowodzi rozstawienia ani jego momentu.',
           *(['- **Formy jednostek:** przy jednostce pokazujemy jej formy spoza list '
              'presetów, tak jak opisują je dane gry: cykl transformacji z pilotami '
              '(`transformations`), parę ląd/przestrzeń (`mapTransformation`), formę po '
              'przebudzeniu zmieniającym rekord (`awakes`), wariant do wyboru w bazie '
              '(`retrofits`) i formę po połączeniu (`uniteds`). Formy mają własne karty '
              'pod kartą formy bazowej; formy o tej samej nazwie i rodzaju pokazano '
              'w misji raz. Łączeń nieobecnych w danych (np. Cybaster→Cybird — w grze '
              'tylko cytat bitewny — ani formy Wing Gundam) nie dopisujemy domysłnie: '
              'brak rekordu, brak karty (wymóg właściciela, 2026-11-15).']
             if forms_active else []),
           '- **Fale:** warunki i kolejność zdarzeń nie są w pełni ustalone; rozstawienia z różnych '
           'presetów oraz wariantów nie muszą wystąpić jednocześnie.',
           '- **Profile:** parametry i koszty są bazowe; bronie i umiejętności odczytano z rekordów. '
           'Każda misja zawiera własne profile; tekst encyklopedii podano przy pierwszym wystąpieniu.',
           *(['- **Bohater:** dokument opisuje przebieg z Crossem (postać męska). Postacie mówiące '
              'tylko w dialogach mają wpis bez danych technicznych — sama nazwa, seria i opis '
              'z Encyklopedii. Misje otwierane wyłącznie wariantem bohaterki są pominięte'
              + (': ' + ', '.join(heroine_only) + '.' if heroine_only else '.'),
              '- **Warianty danych:** przy powtórzonej nazwie pokazano jeden rekord — ten '
              'z największą ilością niezerowych danych; numerów „wariant danych 1/2/3” nie ma.',
              '- **Braki:** brakujących elementów nie zastępuje formułka. Gdy rekord nie ma '
              'parametrów, zdolności, rozkazów Ducha, uzbrojenia albo opisu, sekcja po prostu '
              'się nie pojawia. Jednostek i postaci nieoznaczonych w danych („???”) nie ma '
              'na listach ani na kartach.']
             if compact else []),
           '- **Zdolności:** podano nazwy i opisy z lokalizacji zdolności. Nie znaleziono '
           'potwierdzonego powiązania ID zdolności z osobnymi hasłami słownika; nie dopasowujemy ich po nazwie.',
           '- **Zdolności broni:** kolumna „Zdolności — opisy bazowe” podaje właściwości broni nazwane '
           'przez samą grę (`text`/UI: użycie po ruchu, wiązka, kontra, penetracja barier, ignorowanie '
           'rozmiaru, efekty osłabiające, broń MAP) razem z ich bazowymi opisami z tabeli `system_text`. '
           'Właściwość „wiązka” bierzemy z pola `powerType` (1) — powiązanie odczytane z nazw broni, '
           'nie z tekstu gry, więc jest oznaczone jako wniosek.',
           *(['- **Serie:** każda karta maszyny i postaci podaje serię, z której pochodzi '
              '(`ipnameId` rekordu → tabela `ip_name`); gdy danych nie ma, wiersz jest pomijany.'
              ] if compact else
             ['- **Serie:** każda karta maszyny i postaci podaje serię, z której pochodzi (`ipnameId` rekordu '
              '→ tabela `ip_name`). Brak powiązania jest oznaczony wprost.']),
           '- **Opisy w encyklopedii:** pokazujemy tylko **pierwszą część** wpisu — maszyny, postaci, '
           '**serii** i haseł ze słownika — tę, którą gra pokazuje od początku. Dalsze części odsłaniają '
           'wydarzenia fabularne, a dane gry nie mówią po którym, więc nie przypisujemy ich do misji; leżą '
           'w sekcji „Teksty encyklopedii, których gra jeszcze nie pokazuje” na końcu dokumentu.',
           '- **Premie:** premii asa i bonusów modyfikacji nie ma — na prośbę właściciela (2026-11-08) '
           'usunięte z kart.',
           '- **Hasła encyklopedii w dialogach:** pod każdą misją hasła słownika gry, których tytuł '
           'występuje w dialogach tej misji. Dopasowanie jest tekstowe (tytuł japoński w tekście japońskim), '
           'więc odmiana tytułu w kwestii może je pominąć; hasła o długości jednego znaku pomijamy jako '
           'nierozstrzygalne. Hasła opisujące postacie i mechy są pominięte — mają własne wpisy wyżej; '
           'podział 78 haseł słownika jest ręczny (`data/dictionary_word_kinds.json`).',
           '- **Serie:** pod każdą misją serie reprezentowane przez mechy i pilotów tej misji. Numer serii '
           '(`ipnameId`) pochodzi z rekordów gry, tytuł z tabeli `ip_name`, opis z tabeli `dic_text_name` '
           'encyklopedii. Seria bez hasła w grze jest tak oznaczona (`onDictionaryExist: 0`). To, że '
           'jednostka jest w presecie misji, nie dowodzi, że występuje w każdej fali.',
           '- **Opisy serii:** indeks słownika odzyskany z gry nie zawiera wierszy dwóch serii — '
           '„SSSS.DYNAZENON” i „New Story of AURA BATTLER Dunbine” — choć gra oznacza je jako mające hasło. '
           'Ich tekst jest w `dic_text_name`: wiersze w tej tabeli idą w kolejności serii z Encyklopedii, '
           'a każda seria ma tam dwa wiersze (tak pokazuje 16 serii obecnych w indeksie). Przypisanie '
           'wynika więc z kolejności i liczby wierszy, nie z podobieństwa tekstu, i stosujemy je tylko, '
           'gdy liczba wierszy zgadza się co do jednego.',
           '- Braki polskiego tekstu, definicji, hasła lub rozstrzygnięcia referencji są jawnie oznaczone.', '',
           '## Katalog misji', '']
    for i, mission in zip(numbers, missions):
        scope = mission['collection']
        if compact and choice(reader, mission) == 'F':
            # Owner requirement (2026-11-23): the document follows Cross (male), so a
            # mission that only the heroine's branch opens is not described at all.
            continue
        title = mission_title(reader, mission)
        prefix = mission_prefix(reader, mission, i) if wiki_active else f'Misja {i}'
        label = display(cleaned(title)) if prefix is None else f'{prefix} — {display(cleaned(title))}'
        out += [f'### {label}', '']
        results, participants = deployments_for_mission(
            reader, mission, alternatives=(edition == 'PL2'),
            hero=(choice(reader, mission) if compact else None))
        if compact:
            robot_canon, robot_order = canonical_variants(reader, 'robot', participants['robot'], scope)
            pilot_canon, _pilot_variants = canonical_variants(reader, 'pilot', participants['pilot'], scope)
        else:
            robot_canon, robot_order, pilot_canon = {}, [], {}

        def shown(kind, value, canon):
            """One placement field as names; compact drops gaps and data variants."""
            if value.startswith('['):
                return '' if compact else display(value)
            names = []
            for part in value.split(' / '):
                target = canon.get(part, part) if compact else part
                name = display(cleaned(name_for(reader, kind, target, scope)))
                if compact and is_unknown(name):
                    continue
                if name not in names:
                    names.append(name)
            return ' lub '.join(names)

        mission_sides = []
        for side in ('Jednostki gracza', 'Pozostałe grupy', 'Rejestr jednostek', 'Brak presetu'):
            items = results.get(side, set())
            if not items:
                continue
            displayed_entries = set()
            side_lines = []
            for robot, pilot, crew, group in sorted(items):
                rname = shown('robot', robot, robot_canon)
                pname = shown('pilot', pilot, pilot_canon)
                if compact:
                    if not rname:
                        continue
                    entry = f'  - **{rname}**' + (f' — pilot główny: {pname}' if pname else '')
                else:
                    entry = f'  - **{rname}** — pilot główny: {pname}'
                if crew:
                    crew_names = [shown('pilot', c, pilot_canon) for c in crew]
                    crew_names = [name for name in dict.fromkeys(crew_names) if name]
                    if crew_names:
                        entry += ' — piloci wspierający w presecie: ' + ', '.join(crew_names)
                if group:
                    match = re.fullmatch(r'(Blue|Red)(\d+)', group)
                    group_label = ({'Blue': 'niebieska', 'Red': 'czerwona'}[match[1]] + ' ' + match[2]) if match else group
                    entry += ' — grupa ' + display(group_label)
                if forms_active:
                    annotation = forms_annotation(
                        reader, reader.definition('listRobotBaseData', robot, scope), scope)
                    if annotation:
                        entry += ' — ' + annotation
                if entry not in displayed_entries:
                    side_lines.append(entry)
                    displayed_entries.add(entry)
            if side_lines:
                mission_sides += [f'**{side}:**', ''] + side_lines + ['']
        if mission_sides or not compact:
            out += mission_sides + ['---', '']
        cards = []
        exclude_forms = set(participants['robot'])
        form_names = set()
        if compact:
            for identity in robot_order:
                record = reader.definition('listRobotBaseData', identity, scope)
                if not record:
                    continue
                cards += robot_card(reader, record, scope, seen, '',
                                    hidden=hidden, weapon_texts=weapon_texts, compact=True)
                if forms_active:
                    cards += form_cards(reader, record, cleaned(name_for(reader, 'robot', identity, scope)),
                                        scope, seen, hidden, weapon_texts, exclude_forms, form_names,
                                        compact=True)
            if cards:
                out += ['#### Domyślne mechy i jednostki w misji', ''] + cards
        else:
            out += ['#### Domyślne mechy i jednostki w misji', '']
            robot_names = [cleaned(name_for(reader, 'robot', x, scope)) for x in sorted(participants['robot'])]
            robot_counts, robot_seen = collections.Counter(robot_names), collections.Counter()
            for identity, name in zip(sorted(participants['robot']), robot_names):
                record = reader.definition('listRobotBaseData', identity, scope)
                if record:
                    robot_seen[name] += 1
                    suffix = f' — wariant danych {robot_seen[name]}' if robot_counts[name] > 1 else ''
                    out += robot_card(reader, record, scope, seen, suffix,
                                      hidden=hidden, weapon_texts=weapon_texts)
                    if forms_active:
                        out += form_cards(reader, record, name, scope, seen, hidden,
                                          weapon_texts, exclude_forms, form_names)
                else:
                    out += ['## Nieustalona jednostka', '', '[BRAK DEFINICJI JEDNOSTKI]', '', '---', '']
        story = story_characters(reader, mission)
        for identity in participants['faces']:
            face = reader.definition('listFacialSettingData', identity, scope)
            if face:
                story.setdefault(identity, {'name': name_for(reader, 'pilot', identity, scope),
                                            'pilot': None, 'facial': face})
        if not compact:
            # Outside the compact format a speaking pilot keeps a full card; the owner
            # asked (2026-11-23) for the minimal entry instead, because talking in a
            # scene does not put that character into the deployment.
            for data in story.values():
                if data and data['pilot']:
                    participants['pilot'].add(data['pilot']['id'])
        pilot_cards = []
        pilot_owners = set()
        if compact:
            pilot_order = _pilot_variants
            for identity in pilot_order:
                record = reader.definition('listPilotBaseData', identity, scope)
                if not record:
                    continue
                pilot_owners.update({record.get('facialId') or identity, identity})
                pilot_cards += pilot_card(reader, record, scope, seen, hidden=hidden, compact=True)
            # A speaker whose record is a data variant of a deployed pilot keeps the
            # deployed card only; the dialogue list adds just names that are missing.
            pilot_owners.update(cleaned(name_for(reader, 'pilot', identity, scope))
                                for identity in pilot_order)
        else:
            out += ['#### Piloci i postacie występujące w misji', '']
            pilot_names = [cleaned(name_for(reader, 'pilot', x, scope)) for x in sorted(participants['pilot'])]
            pilot_counts, pilot_seen = collections.Counter(pilot_names), collections.Counter()
            for identity, name in zip(sorted(participants['pilot']), pilot_names):
                record = reader.definition('listPilotBaseData', identity, scope)
                if record:
                    pilot_owners.add(record.get('facialId') or identity)
                    pilot_seen[name] += 1
                    suffix = f' — wariant danych {pilot_seen[name]}' if pilot_counts[name] > 1 else ''
                    out += pilot_card(reader, record, scope, seen, suffix, hidden=hidden)
                else:
                    out += ['#### Nieustalony pilot', '', '[BRAK DEFINICJI PILOTA]', '', '---', '']
        if pilot_cards:
            out += ['#### Piloci i postacie występujące w misji', ''] + pilot_cards
        if compact:
            dialog, dialog_names = [], set()
            ordered = sorted(story.items(), key=lambda kv: (cleaned(kv[1]['name']).lower()
                                                           if kv[1] else '', kv[0]))
            for owner, data in ordered:
                if not data:
                    continue
                name = cleaned(data['name'])
                if owner in pilot_owners or name in pilot_owners:
                    continue
                if is_unknown(name) or name in dialog_names:
                    continue
                face = reader.definition('listFacialSettingData', owner, scope) or {}
                series = cleaned(series_title(reader, face.get('ipnameId'), scope))
                block = [f'#### {display(name)}', '']
                if known_series(series):
                    block += [f'**Seria:** {display(series)}', '']
                block += first_dictionary(reader, 'pilot', facial_dictionary_ids(reader, owner, scope),
                                          seen, hidden=hidden, label=name,
                                          series_id=face.get('ipnameId'), compact=True)
                if len(block) > 2:
                    dialog += block + ['---', '']
                    dialog_names.add(name)
            if dialog:
                out += ['#### Postacie występujące tylko w dialogach', ''] + dialog
        else:
            for owner, data in sorted(story.items()):
                if owner in pilot_owners:
                    continue
                if not data:
                    out += ['#### ' + display(owner), '', '[BRAK POWIĄZANIA POSTACI]', '', '---', '']
                    continue
                out += ['#### ' + display(cleaned(data['name'])), '', '*Postać dialogowa; brak potwierdzonego rekordu pilota.*', '']
                face = reader.definition('listFacialSettingData', owner, scope) or {}
                out += [f'**Seria:** {display(cleaned(series_title(reader, face.get("ipnameId"), scope)))}', '']
                out += first_dictionary(reader, 'pilot', facial_dictionary_ids(reader, owner, scope), seen,
                                        hidden=hidden, label=cleaned(data['name']),
                                        series_id=face.get('ipnameId'))
                out += ['---', '']
        out += dictionary_sections(reader, mission, participants, story, scope,
                                   terms, kinds, hidden=hidden, titles=titles,
                                   parts_map=parts_map)
    out += unlocked_sections(reader, hidden)
    return '\n'.join(out)


def build(source_dir, index, plan, links_path, out):
    if out.exists():
        raise ValueError('refusing to overwrite output')
    index_bytes = index.read_bytes()
    graph = json.loads(index_bytes)
    if graph.get('compaction', {}).get('source_sha256') != source_fingerprints(source_dir):
        raise ValueError('compacted index does not match the source fingerprints')
    data = json.loads(plan.read_bytes())
    verify_sources(data, source_dir)
    reader = Reader(graph, jsonl(source_dir / 'scenario.jsonl'), jsonl(source_dir / 'tables.jsonl'),
                    [data], links=json.loads(links_path.read_bytes()))
    missions = [m for m in graph['missions'] if m['collection'] == 'MissionData' and m.get('source_index') in range(8)]
    missions.sort(key=lambda x: x['source_index'])
    if [m['source_index'] for m in missions] != list(range(8)):
        raise ValueError('first seven missions and prologue not unique')
    files = {}
    counts = {}
    for i, mission in enumerate(missions):
        body, count = episode(reader, mission, i)
        files[f'srwy_episode_{i:02d}_PL.md'] = body
        counts[mission['id']] = count
    files['srwy_mission_deployments.md'] = deployment_document(reader, missions[1:])
    files['README.md'] = ('# Czytanki SRW Y — pierwsza zwrotka PL1\n\n'
        'Prolog i siedem pierwszych przetłumaczonych misji. Misje 1 i 2 to alternatywne początki '
        'z bohaterem i bohaterką. Sceny sytuacyjne nie mają potwierdzonej chronologii wywołań.\n\n'
        'Zestawienie jednostek i profili: [srwy_mission_deployments.md](srwy_mission_deployments.md). '
        'Brakujące tłumaczenia i powiązania są oznaczone.\n\n' +
        '\n'.join(f'- [{"Prolog" if i == 0 else "Misja " + str(i)}](srwy_episode_{i:02d}_PL.md)' for i in range(8)) + '\n')
    out.mkdir(parents=True)
    for name, body in files.items():
        (out / name).write_text(body, encoding='utf-8', newline='\n')
    archive = archive_bytes(files)
    (out / 'srwy_reading_PL1_OE_style.zip').write_bytes(archive)
    receipt = {'missions': [m['id'] for m in missions], 'scene_rows': counts,
               'translated_used': len(reader.used), 'missing': len(reader.missing)}
    (out / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir', type=Path, required=True)
    p.add_argument('--index', type=Path, required=True)
    p.add_argument('--translations', type=Path, required=True)
    p.add_argument('--links', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(build(args.source_dir, args.index, args.translations, args.links, args.out), ensure_ascii=False))


if __name__ == '__main__':
    main()
