"""Łamanie polskich tekstów w polach, których gra sama nie zawija.

Zrzuty właściciela z 2026-12-22: opisy zdolności, umiejętności i Duchów w panelu
„Efekt” i w okienku „Słownik pojęć” wychodzą poza ramkę jako jedna długa linia.
Angielski ma w tych polach ręczne przejścia do nowej linii, a polski przekład
przychodzi jedną linią na pole, więc przejścia musimy wstawić sami.

Skąd szerokość: z samej gry. Budżet rodziny tabel to (w przybliżeniu) najszersza
linia, jaką angielska wersja łamie w tym polu — mierzona szerokościami znaków
Noto Sans, które wyglądem odpowiada czcionce gry (1000 = 1 em). To porównanie
z EN, a nie pomiar pikseli: ekran potrafi jeszcze ścieśnić litery.

Czego nie łamiemy: scen (okno dialogowe zawija samo), słownika `dic_text_*`
(zawija sam, angielskie linie są kilkukrotnie szersze) oraz etykiet i nazw.

Struktura (akapity, punkty, „jeden efekt w linii”) ginie w przekładzie
jednoliniowym. Punkty „- ” odtwarzamy z japońskiego „・”; w opisach każde zdanie
wraca do tej linii, w której stało po japońsku (albo po angielsku), o ile liczba
zdań się zgadza; akapity i pozostałe przejścia zapisane są
w `translations/layout_structure.json` (sam tekst z przejściami — pasuje tylko,
gdy po zwinięciu białych znaków jest identyczny z przekładem).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

STRUCTURE_PATH = Path(__file__).resolve().parents[1] / 'translations' / 'layout_structure.json'

# Szerokości znaków Noto Sans Medium (fontsource 5.3.1, OFL), 1000 = 1 em.
_ADVANCE_GROUPS = {
    187: '‘’',
    237: "'",
    260: ' ',
    270: 'ijlíï',
    272: '.:ł',
    273: '!,;',
    290: 'J',
    312: '()',
    321: '-',
    330: '[]',
    354: 'I',
    357: 'f',
    383: 't',
    384: '{}“”',
    385: '/',
    423: 'r',
    429: '"',
    434: '_',
    445: '„',
    447: '?',
    477: 'zźż',
    486: 'sś',
    491: 'cć',
    500: '–',
    527: 'v',
    528: 'Fy',
    534: 'L',
    536: 'Ł',
    543: 'x',
    548: '*',
    550: 'SŚ',
    557: 'EÉĘ',
    559: 'k',
    562: 'T',
    572: '$+0123456789<=>a~×áâäąę',
    574: 'ZeéŹŻ',
    584: 'Y',
    610: 'P',
    611: 'Xoóö',
    615: 'V',
    620: 'bdgpq',
    627: 'hnuüń',
    632: 'KR',
    635: 'CĆ',
    646: '#',
    654: 'B',
    655: 'AĄ',
    727: 'G',
    731: 'D',
    737: '&',
    738: 'UÜ',
    748: 'H',
    773: 'Ń',
    776: 'N',
    784: 'OQÓ',
    807: 'w',
    810: '…',
    852: '%',
    899: '@',
    918: 'M',
    941: 'W',
    947: 'm',
    1000: '—',
}
ADVANCE = {char: width for width, chars in _ADVANCE_GROUPS.items() for char in chars}

#: Najszerszy wiersz w jednostkach Noto (patrz docstring). W nawiasie — ile
#: angielski faktycznie używa w wierszach łamanych ręcznie (PLAN_PL10).
BUDGET = {
    'spirit_command': 33000,          # EN 32,5 tys.
    'skill_active': 40000,            # EN 41,4 tys.; okienko „Słownik” ~40 tys.
    'skill_active_search': 40000,     # EN 43,0 tys.
    'skill_program': 36000,           # EN 35,4 tys.
    'active_ability': 40000,          # EN 40,2 tys.
    'active_ability_search': 40000,   # EN 40,2 tys.
    'power_parts': 40000,             # EN 43,1 tys.
    'custom_bonus': 34000,            # EN 33,2 tys.
    'fullcustom_bonus': 34000,
    'ace_bonus': 31000,               # EN 30,3 tys.
    'stgmemory': 26000,               # EN 25,7 tys.
    'assist_text': 30500,             # EN 30,2 tys.
    'strategypart_pilotmess': 23000,  # EN 22,4 tys.
    'battle_voice': 36000,            # EN 35,8 tys.
    'ICE_operation': 35000,           # EN typowo ≤ 34,3 tys.
    'tutorial_text': 36000,           # EN 99% linii ≤ 34 tys. (wyjątki do 45 tys.)
    'dialog_text': 35000,             # EN 34,4 tys.
    'prologue': 36000,                # EN typowo ≤ 35 tys. (jedna linia 39,9 tys.)
    'mission_outline': 44000,         # EN 43,8 tys.
    'mission_detail': 26000,          # EN 25,9 tys.
    'mission_open_cond': 26000,       # EN 25,5 tys.
}
#: Pola opisów w `system_text` rozpoznajemy po przedrostku klucza (ten sam
#: zasób = ten sam widget); etykiety z tych grup i tak mieszczą się w budżecie.
SYSTEM_BUDGET = {
    '00000019': 35000,  # właściwości broni
    '00ac76d8': 29500,  # premie nowej gry+
    '00d07487': 26500,  # polecenia asysty
    '00d9bdf2': 27000,  # efekty na sojuszników
    '013c9a25': 27000,  # Duchy w opisach
    '01561495': 29500,  # opisy z Duchem
}
#: Rodziny opisów, w których oryginał pisze efekty w osobnych liniach.
ALIGNED = {'spirit_command', 'skill_active', 'skill_active_search', 'skill_program',
           'active_ability', 'active_ability_search', 'power_parts', 'custom_bonus',
           'fullcustom_bonus', 'ace_bonus', 'stgmemory', 'assist_text', 'system_text',
           'dialog_text'}
#: Opisy misji trzymają liczbę linii angielskiego (zgłoszenie z 2026-11-08).
KEEP_EN_LINE_COUNT = {'mission_detail', 'mission_outline'}
HANGING_INDENT = '\u3000'
#: Od tylu linii angielskiego pole uznajemy za wysokie (samouczki, komunikaty).
TALL = 6

_BULLET_SOURCE = re.compile(r'^[\u3000 ]*[・●]')
_SPAN = re.compile(r"<link=[^>]*>.*?</link>|<[^>]*>|\{[^}]*\}|\[[^\]]*\]|「[\s]*」"
                   r"|(?<![\w'])'[^'\n]{1,40}'(?![\w'])|„[^”\n]{1,60}”|«[^»\n]{1,60}»")
_TAG = re.compile(r'<[^>]*>')
_SPRITE = re.compile(r'<sprite\b[^>]*>')
_SPACE_TAG = re.compile(r'<space=[^>]*>')
_NAME_SLOT = re.compile(r'\[[pr]\d*:\]|\$p\d*\$')
_NUMBER_SLOT = re.compile(r'\{\d+\}|\[i:\]|\$number\$')
_ONE_LETTER = {'a', 'i', 'o', 'u', 'w', 'z'}
_PREPOSITIONS = {'do', 'na', 'od', 'po', 'za', 'ze', 'we', 'ku', 'bez', 'dla', 'nad',
                 'pod', 'przy', 'przez', 'przed'}
_CONJUNCTIONS = {'oraz', 'lub', 'albo', 'że', 'by', 'bo', 'czy', 'gdy', 'jak', 'niż'}


def family(table: str) -> str:
    return re.sub(r'-DLC\d+$', '', table or '')


def budget_for(row: dict) -> int | None:
    name = family(row.get('table', ''))
    if name == 'system_text':
        return SYSTEM_BUDGET.get(str(row.get('key', '')).split(':')[0])
    return BUDGET.get(name)


def collapse(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def width(text: str) -> int:
    """Szerokość w jednostkach Noto; znaczniki sterujące nie zajmują miejsca."""
    text = _SPRITE.sub('　', text)
    text = _SPACE_TAG.sub('　　', text)
    text = _TAG.sub('', text)
    text = _NAME_SLOT.sub('Xxxxxxxx', text)
    text = _NUMBER_SLOT.sub('00', text)
    return sum(ADVANCE.get(c, 1000 if ord(c) > 0x2E80 else 600) for c in text)


def tokenize(text: str) -> list[str]:
    """Słowa do łamania; znaczniki, pola i cytowane nazwy pozostają w całości."""
    spans = [match.span() for match in _SPAN.finditer(text)]
    tokens, current = [], []
    for index, char in enumerate(text):
        if char == ' ' and not any(a <= index < b for a, b in spans):
            if current:
                tokens.append(''.join(current))
                current = []
        else:
            current.append(char)
    if current:
        tokens.append(''.join(current))
    return tokens


def _break_penalty(before: str, after: str) -> float:
    """Kara (w tys.² jednostek) za przejście między słowami `before` i `after`."""
    bare = _TAG.sub('', before).strip('„”"\'()').lower()
    following = _TAG.sub('', after)
    penalty = 0.0
    if bare in _ONE_LETTER:
        penalty += 1000          # sierotka
    elif bare in _PREPOSITIONS:
        penalty += 14
    elif bare in _CONJUNCTIONS:
        penalty += 8
    elif bare == 'nie':
        penalty += 20
    if re.search(r'[.!?…]["\')”]*$', _TAG.sub('', before)):
        penalty -= 8
    elif re.search(r'[,;:]$', before):
        penalty -= 4
    if re.match(r'[+\-−x×]?\d', following) or re.match(r'[–—-]$', following):
        penalty += 6 if following[0].isdigit() else 20
    return penalty


def _greedy_count(widths: list[int], space: int, limit: int) -> int:
    count, line = 1, -space
    for value in widths:
        if line >= 0 and line + space + value > limit:
            count, line = count + 1, value
        else:
            line += space + value
    return count


def wrap_segment(text: str, limit: int, lines: int = 1, indent: str = '') -> list[str]:
    """Podziel jeden akapit na możliwie mało, możliwie równych linii."""
    tokens = tokenize(text)
    if not tokens:
        return ['']
    widths = [width(token) for token in tokens]
    space, gap = ADVANCE[' '], width(indent)
    total = sum(widths) + space * (len(tokens) - 1)
    count = max(_greedy_count(widths, space, limit - gap), min(lines, len(tokens)))
    if count == 1:
        return [' '.join(tokens)]
    target = (total + gap * (count - 1)) / count
    size = len(tokens)
    best = [[(float('inf'), 0)] * (count + 1) for _ in range(size + 1)]
    best[0][0] = (0.0, 0)
    for end in range(1, size + 1):
        for k in range(1, count + 1):
            line = -space
            for start in range(end - 1, -1, -1):
                line += widths[start] + space
                extra = gap if start else 0
                if line + extra > limit and end - start > 1:
                    break
                previous = best[start][k - 1][0]
                if previous == float('inf'):
                    continue
                cost = previous + ((line + extra - target) / 1000) ** 2
                if start:
                    cost += _break_penalty(tokens[start - 1], tokens[start])
                if cost < best[end][k][0]:
                    best[end][k] = (cost, start)
    if best[size][count][0] == float('inf'):
        return [' '.join(tokens)]
    result, end = [], size
    for k in range(count, 0, -1):
        start = best[end][k][1]
        result.append(' '.join(tokens[start:end]))
        end = start
    result.reverse()
    return result[:1] + [indent + line for line in result[1:]]


#: Skróty, po których kropka nie kończy zdania.
_ABBREVIATIONS = {'maks', 'max', 'min', 'np', 'itp', 'itd', 'm.in', 'tj', 'tzw', 'ok', 'ang',
                  'godz', 'pkt', 'dot', 'nr', 'poz', 'wg', 'vs', 'św', 'dr', 'mr', 'st', 'jr',
                  'approx', 'incl',
                  # skróty z wąskich pól przekładu (nazwy umiejętności, premie)
                  'kryt', 'końc', 'otrz', 'obraż', 'zad', 'ulepsz', 'umiejętn', 'zestrzel',
                  'strat', 'takt', 'penetr', 'param', 'dowodz', 'prawdz', 'ign', 'zewn',
                  'anim', 'mob', 'szer', 'wzm', 'wzmacn', 'ochr'}
_SENTENCE_BREAK = re.compile(r'[.!?…]+["\'”’»)\]]*(?= +[^a-ząćęłńóśźż ])')
_JP_CLOSED = re.compile(r'[。！？!?）)】」』…]$')
_JP_NEW = re.compile(r'^[（(※■●▼◆＜<【]')
_JP_STOP = re.compile(r'[。！？!?]+[）)」』]?')


def sentences(text: str) -> list[str]:
    """Zdania tekstu; skróty i inicjały („maks.”, „A. Advent”) nie dzielą."""
    cuts = []
    for match in _SENTENCE_BREAK.finditer(text):
        word = re.search(r"[^\s(\['\"„]*$", text[:match.start()])[0]
        if text[match.start()] == '.' and (word.lower() in _ABBREVIATIONS
                                           or re.fullmatch(r'(?:\w\.)*[A-ZĄĆĘŁŃÓŚŹŻ]', word)):
            continue
        cuts.append(match.end())
    pieces = [text[a:b].strip() for a, b in zip([0, *cuts], [*cuts, len(text)])]
    return [piece for piece in pieces if piece]


def _jp_statements(source: str) -> list[int]:
    """Ile zdań ma każda „linia znaczeniowa” japońskiego (bez łamań w pół zdania)."""
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    logical: list[str] = []
    for line in lines:
        previous = logical[-1] if logical else ''
        if previous and not (_JP_CLOSED.search(previous) or '：' in previous
                             or _JP_NEW.match(line)):
            logical[-1] = previous + line
        else:
            logical.append(line)
    return [sum(1 for piece in _JP_STOP.split(line) if piece.strip('）)」』 ')) for line in logical]


def _en_statements(source: str) -> list[int]:
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    logical: list[str] = []
    for line in lines:
        previous = logical[-1] if logical else ''
        if previous and not (re.search(r'[.!?…)\]:"”]$', previous) or re.match(r'[(\[※]', line)):
            logical[-1] = previous + ' ' + line
        else:
            logical.append(line)
    return [len(sentences(line)) for line in logical]


def _group(pieces: list[str], counts: list[int]) -> list[str] | None:
    if len(counts) < 2 or 0 in counts or sum(counts) != len(pieces):
        return None
    groups, start = [], 0
    for count in counts:
        groups.append(' '.join(pieces[start:start + count]))
        start += count
    return groups


def aligned_paragraphs(flat: str, row: dict) -> list[str] | None:
    """Akapity japońskiego, o ile liczba zdań przekładu się zgadza."""
    paragraphs = [part for part in re.split(r'\n[ \t\u3000]*\n', row.get('jp') or '')
                  if part.strip()]
    groups = _group(sentences(flat), [sum(_jp_statements(part)) for part in paragraphs])
    if groups is None:
        return None
    return [line for group in groups for line in ('', group)][1:]


def aligned_lines(flat: str, row: dict) -> list[str] | None:
    """Zdania przekładu rozłożone na linie tak, jak w japońskim (lub angielskim)."""
    if family(row.get('table', '')) not in ALIGNED or '<br>' in flat:
        return None
    pieces = sentences(flat)
    for counts in (_jp_statements(row.get('jp') or ''), _en_statements(row.get('en') or '')):
        groups = _group(pieces, counts)
        if groups:
            return groups
    return None


@lru_cache(maxsize=None)
def structure() -> dict[str, str]:
    if not STRUCTURE_PATH.is_file():
        return {}
    data = json.loads(STRUCTURE_PATH.read_text(encoding='utf-8'))
    return {collapse(entry): entry for entry in data['entries']}


def semantic_lines(text: str, row: dict) -> list[str]:
    """Przejścia znaczeniowe (akapity, punkty, etykiety), jeszcze bez szerokości."""
    flat = collapse(text)
    if flat in structure():
        return structure()[flat].split('\n')
    lines = [flat]
    source = [line for line in (row.get('jp') or '').splitlines() if line.strip()]
    bullets = sum(1 for line in source if _BULLET_SOURCE.match(line))
    if bullets:
        parts = [part for part in re.split(r'(?:^| )(?=- )', flat) if part]
        marked = sum(1 for part in parts if part.startswith('- '))
        if marked == bullets:
            lines = parts
    elif source and source[-1].rstrip().endswith((':', '：')) and flat.endswith(':'):
        head = re.match(r'^(.*[.!?…])\s+([^.!?…]+:)$', flat)
        if head:
            lines = [head[1], head[2]]
    if len(lines) == 1 and '<br>' not in flat:
        lines = aligned_paragraphs(flat, row) or lines
    # Kolorowy blok z własnej linii japońskiego, o ile to w przekładzie nowe zdanie
    # (a nie ciąg dalszy zdania, jak „気力を / <CS>+20<CE>する”).
    if any(line.lstrip().startswith('<CS>') and _JP_CLOSED.search(_TAG.sub('', previous).strip())
           for previous, line in zip(source, source[1:])):
        lines = [piece for line in lines for piece in re.split(r'(?<=[.!?…]) (?=<CS>)', line)]
    return [piece for line in lines for piece in (re.split(r'(?<=<br>)', line) if line else [''])
            if piece or not line]


def _fill(parts: list[str], limit: int, keep: int) -> list[str]:
    out = []
    for part in parts:
        if not part.strip():
            out.append('')
            continue
        indent = HANGING_INDENT if part.startswith('- ') else ''
        out.extend(wrap_segment(part, limit, keep, indent))
    return out


def wrap(text: str, row: dict) -> str:
    """Złam przekład pod pole z wiersza `row`; bez budżetu — nic nie zmieniaj."""
    limit = budget_for(row)
    if limit is None or not collapse(text):
        return text
    parts = semantic_lines(text, row)
    # Wysokość pola: tyle wierszy (z pustymi), ile ma w nim oryginał.
    english = (row.get('en') or '').strip().splitlines()
    japanese = (row.get('jp') or '').strip().splitlines()
    filled = sum(1 for line in english if line.strip())
    keep = filled if family(row.get('table', '')) in KEEP_EN_LINE_COUNT else 1
    groups = aligned_lines(collapse(text), row) if len(parts) == 1 else None
    if len(parts) > 1:
        keep = 1
    elif keep == 1 and not groups and width(text) <= limit:
        return text                   # mieści się: nie ruszaj ani bajtu
    out = _fill(parts, limit, keep)
    if len(english) >= TALL and len(out) > len(english):
        # Długie pole: gra raczej ścieśni litery, niż zmieści dodatkową linię.
        for percent in (105, 110, 115, 120):
            wider = _fill(parts, limit * percent // 100, keep)
            if len(wider) <= len(english):
                out = wider
                break
    if groups:
        grouped = _fill(groups, limit, 1)
        # Układ jak w oryginale, ale nie wyższy, niż pole na pewno mieści.
        if len(grouped) <= max(len(out), len(english), len(japanese)):
            out = grouped
    return '\n'.join(out).replace('<br>\n', '<br>')
