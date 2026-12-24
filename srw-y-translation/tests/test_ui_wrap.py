"""Łamanie tekstów, których gra sama nie zawija (zrzuty właściciela z 2026-12-22).

PL10 wstawiał opisy zdolności, umiejętności i Duchów jako jedną długą linię,
która wychodziła poza ramkę panelu „Efekt” i okienka „Słownik pojęć”.
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from pl_import import UI_EN_WRAP_KEYS, layout, token_counts  # noqa: E402
import ui_wrap  # noqa: E402


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


PL10 = load('translations/pl10/PLAN_PL10.json')
CURRENT = load(load('translations/current_release.json')['plan'])


def row(table: str, key: str, plan: dict = PL10) -> dict:
    return {**plan['tables'][table][key], 'table': table, 'key': key, 'import_kind': 'table'}


def translator_line(record: dict) -> str:
    """Tekst, jaki przychodzi w zwrotce: jedna linia na pole."""
    return ui_wrap.collapse(record['pl'])


def wrapped(table: str, key: str) -> list[str]:
    record = row(table, key)
    out = layout(translator_line(record), record).strip('\r\n')
    assert ui_wrap.collapse(out) == translator_line(record)
    assert token_counts(out) == token_counts(translator_line(record))
    return out.split('\n')


@pytest.mark.parametrize('table,key', [
    # okienko „Słownik pojęć”
    ('spirit_command', '0000053a:b320b02e'),
    ('spirit_command', '0000053a:b320b030'),
    ('spirit_command', '0000053a:b320b031'),
    # panel „Efekt” i Data Help
    ('active_ability', '0000093d:6020b000'),
    ('active_ability-DLC3', '0015d966:afe0b000'),
    ('active_ability_search', '000008c3:e260b000'),
    ('skill_active', '0000068a:3420b000'),
    ('skill_active', '0000068a:3460b022'),
    ('skill_active-DLC1', '00202ee6:0520b007'),
    ('skill_active_search', '00000651:42e0b000'),
    ('skill_program', '0000060d:55e0b00c'),
])
def test_reported_descriptions_are_broken_within_the_english_width(table, key):
    record = row(table, key)
    assert '\n' not in record['pl'].strip('\r\n'), 'wiersz PL10 był jedną linią'
    lines = wrapped(table, key)
    assert len(lines) >= 2
    assert all(ui_wrap.width(line) <= ui_wrap.budget_for(record) for line in lines)


def test_every_effect_keeps_its_own_line_like_the_original():
    # „Morale +5” i „Duch przy 150+” to po japońsku dwie linie, mimo że po polsku
    # zmieściłyby się w jednej.
    record = {'table': 'ace_bonus', 'key': 'x', 'import_kind': 'table',
              'jp': '出撃時、気力＋１０。\n最終回避率＋１５％。', 'en': '+10 Morale.\n+15% evasion.'}
    assert layout('Morale startowe +10. Końcowy unik +15％.', record) == \
        'Morale startowe +10.\nKońcowy unik +15％.'


def test_abbreviations_and_initials_do_not_end_a_sentence():
    text = 'Maks. SP C.C. +20, szansa kryt. i obrona. Daje część A. Adventu itp. Działa raz.'
    assert ui_wrap.sentences(text) == [
        'Maks. SP C.C. +20, szansa kryt. i obrona.',
        'Daje część A. Adventu itp. Działa raz.']


def test_bullets_get_their_lines_and_a_hanging_indent():
    record = {'table': 'ICE_operation', 'key': 'x', 'import_kind': 'table',
              'jp': '・敵を撃墜するとパーツが手に入る。\n・注意しよう。', 'en': '・One.\n・Two.'}
    text = ('- Zestrzelenie wroga z częścią ulepszającą daje ci tę część, '
            'sprawdź na ekranie parametrów, jaką część ma wróg. - Uważaj.')
    lines = layout(text, record).split('\n')
    assert lines[0].startswith('- ') and lines[-1] == '- Uważaj.'
    assert all(line.startswith('\u3000') for line in lines[1:-1])


def test_paragraphs_follow_the_japanese_when_sentence_counts_match():
    record = {'table': 'prologue', 'key': 'x', 'import_kind': 'table',
              'jp': 'こうして世界は平和を取り戻した。\n\nだが、それは\n始まりだった。',
              'en': 'Peace returned.\n\nBut it was only\nthe beginning.'}
    assert layout('Świat odzyskał pokój. Lecz to był dopiero początek.', record) == \
        'Świat odzyskał pokój.\n\nLecz to był dopiero początek.'


def test_dictionary_and_scenes_are_left_to_the_game():
    text = 'Bardzo długie zdanie o bohaterze. ' * 12
    text = text.strip()
    record = {'table': 'dic_text_pilot', 'key': 'x', 'import_kind': 'table',
              'jp': 'あ', 'en': 'A.\n\nB.'}
    assert layout(text, record) == text
    assert layout(text, {'import_kind': 'scene', 'jp': 'あ。\nい。', 'en': 'A.'}) == text


def test_structure_entries_still_match_the_released_text():
    """Gdy tłumacz zmieni akapit, wpis przestaje pasować i przejścia znikają."""
    released = {ui_wrap.collapse(value['pl']) for rows in CURRENT['tables'].values()
                for value in rows.values()}
    entries = load('translations/layout_structure.json')['entries']
    assert len({ui_wrap.collapse(entry) for entry in entries}) == len(entries)
    stale = [entry[:60] for entry in entries if ui_wrap.collapse(entry) not in released]
    assert not stale, 'zaktualizuj translations/layout_structure.json'


def test_released_plan_fits_every_box_it_wraps():
    too_wide, orphans = [], []
    for table, rows in CURRENT['tables'].items():
        for key, value in rows.items():
            record = {**value, 'table': table, 'key': key}
            limit = ui_wrap.budget_for(record)
            if limit is None or (table, key) in UI_EN_WRAP_KEYS:
                continue
            lines = [piece for line in value['pl'].strip('\r\n').split('\n')
                     for piece in line.split('<br>')]
            for index, line in enumerate(lines):
                if ui_wrap.width(line) > limit * 120 // 100 and len(ui_wrap.tokenize(line)) > 1:
                    too_wide.append((table, key, line))
                words = re.sub(r'<[^>]*>', '', line).split()
                following = lines[index + 1] if index + 1 < len(lines) else ''
                if words and following.strip() and words[-1].lower() in {'a', 'i', 'o', 'u', 'w', 'z'}:
                    orphans.append((table, key, line))
    assert not too_wide, too_wide[:5]
    assert not orphans, orphans[:5]


def test_released_mission_texts_stay_within_the_three_lines_english_uses():
    tables = [table for table in CURRENT['tables']
              if ui_wrap.family(table) in ui_wrap.KEEP_EN_LINE_COUNT]
    assert tables
    tall = [(table, key) for table in tables for key, value in CURRENT['tables'][table].items()
            if len(value['pl'].strip('\r\n').split('\n')) > 3]
    assert not tall, tall[:5]
