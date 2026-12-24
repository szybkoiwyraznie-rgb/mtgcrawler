import copy
from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from audit_ui_wrap import audit

UI = ('system_text', '009a8dad:1d60b02a')


def test_reports_more_lines_without_claiming_pixel_fit():
    original = {'tables': {UI[0]: {UI[1]: {'jp': 'jp', 'en': 'One English line of text here.\nThe second line.',
                                           'pl': 'Jeden dwa trzy cztery pięć sześć siedem osiem dziewięć.'}}},
                'scenes': {}, 'accepted': 1}
    updated = copy.deepcopy(original)
    updated['tables'][UI[0]][UI[1]]['pl'] = 'Jeden dwa trzy\ncztery pięć sześć\nsiedem osiem dziewięć.'
    report = audit(original, updated)
    assert report['runtime_tested'] is False
    assert report['warnings']['więcej niepustych linii PL niż EN'] == 1
    assert report['entries'][0]['en_lines'] == 2
    invalid = copy.deepcopy(updated)
    invalid['tables'][UI[0]][UI[1]]['pl'] = 'Zmienione słowa'
    with pytest.raises(ValueError, match='treść'):
        audit(original, invalid)


def test_auto_wrapping_fields_are_out_of_scope_for_en_wrapping():
    # Słownik zawija sam (angielskie linie na setki tysięcy jednostek), więc
    # plan go nie łamie i audyt ma takie zmiany odrzucić.
    for table in ('dic_text_pilot', 'dic_text_word'):
        before = {'tables': {table: {'key': {'jp': 'jp', 'en': 'One English line.', 'pl': 'Jeden wiersz.'}}},
                  'scenes': {}, 'accepted': 1}
        after = copy.deepcopy(before)
        after['tables'][table]['key']['pl'] = 'Jeden\nwiersz.'
        with pytest.raises(ValueError, match='poza zakresem UI'):
            audit(before, after)


def test_description_fields_are_measured_in_font_units():
    table, key = 'skill_active', '0000068a:3420b000'
    before = {'tables': {table: {key: {'jp': 'jp', 'en': 'One English line.\nAnd the second one.',
                                       'pl': 'Jeden wiersz i drugi wiersz.'}}},
              'scenes': {}, 'accepted': 1}
    after = copy.deepcopy(before)
    after['tables'][table][key]['pl'] = 'Jeden wiersz\ni drugi wiersz.'
    report = audit(before, after)
    assert report['warnings'] == {}
    assert report['entries'][0]['en_width_estimate'] == 40000
