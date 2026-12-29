"""Regression tests for translator Q12 (shared JP aliases) and Q13 (choice menus)."""
from pathlib import Path
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import apply_pl_translation as apt  # noqa: E402
import build_translator_package as btp  # noqa: E402


class AliasIndependenceTests(unittest.TestCase):
    def test_same_jp_alias_for_different_people_gets_own_pl(self):
        chars = [
            {'name': 'サラ・ザビアロフ', 'alias': 'サラ',
             'series': 'Zeta', 'desc': ''},
            {'name': 'サラ・タイレル', 'alias': 'サラ',
             'series': 'Gundam X', 'desc': ''},
            {'name': 'サラ・コダマ', 'alias': 'サラ',
             'series': 'King Gainer', 'desc': ''},
            {'name': 'レイ・ザ・バレル', 'alias': 'レイ',
             'series': 'SEED', 'desc': ''},
            {'name': 'レイ・ビームス', 'alias': 'レイ',
             'series': 'Eureka Seven', 'desc': ''},
        ]
        seen = {}
        index = 0
        for ch in chars:
            index += 1
            btp.render_char_element(index, ch, seen)
            index += 1
            block = '\n'.join(btp.render_alias_element(index, ch, seen))
            self.assertIn('   PL:', block)
            self.assertNotIn('powtórzenie elementu', block)

    def test_even_same_name_records_have_independent_chnn_fields(self):
        ch = {'name': '同名', 'alias': 'サラ', 'series': '', 'desc': ''}
        seen = {}
        first = '\n'.join(btp.render_alias_element(1, ch, seen))
        second = '\n'.join(btp.render_alias_element(2, ch, seen))
        self.assertIn('   PL:', first)
        self.assertIn('   PL:', second)
        self.assertNotIn('powtórzenie elementu', second)

    def test_alias_limit_line_keeps_owner(self):
        seen = {}
        btp.render_alias_element(
            1, {'name': 'A', 'alias': 'サラ', 'series': '', 'desc': ''}, seen)
        block = '\n'.join(btp.render_alias_element(
            2, {'name': 'B', 'alias': 'サラ', 'series': '', 'desc': ''}, seen))
        self.assertIn('   postać: B', block)
        self.assertIn('   PL:', block)


class ChoiceMenuTests(unittest.TestCase):
    JP = ('「デンゼル選択」\n'
          '「１．コロニーから脱出する」\n'
          '「２．強奪されたガンダムを取り押さえる」')

    def test_three_pairs_are_written_as_three_game_lines(self):
        pl = '「Wybor Denzila」「1. Uciekamy」「2. Odzyskujemy Gundamy」'
        new, err = apt.build_row_text('デンゼル', self.JP, pl, 96)
        self.assertEqual(err, '')
        body = new.split('\n')[1:]
        self.assertEqual(body, [
            '「Wybor Denzila」',
            '「1. Uciekamy」',
            '「2. Odzyskujemy Gundamy」',
        ])
        self.assertTrue(all(apt.ecols(line) <= 34 for line in body))

    def test_missing_pair_is_rejected(self):
        new, err = apt.build_row_text(
            'デンゼル', self.JP, '「Wybor」「1. A」', 96)
        self.assertIsNone(new)
        self.assertIn('menu wyboru', err)

    def test_no_pairs_is_rejected(self):
        new, err = apt.build_row_text(
            'デンゼル', self.JP, 'Wybor 1. A 2. B', 96)
        self.assertIsNone(new)
        self.assertIn('menu wyboru', err)

    def test_overwide_option_is_rejected_per_line(self):
        pl = '「Wybor」「1. A」「2. ' + 'x' * 40 + '」'
        new, err = apt.build_row_text('デンゼル', self.JP, pl, 96)
        self.assertIsNone(new)
        self.assertIn('linia 3', err)

    def test_token_count_still_enforced(self):
        jp = ('「$n選択」\n'
              '「１．$nをジブラルタル基地に向かわせる」\n'
              '「２．$nを周辺の警戒に当たらせる」')
        pl = '「Wybor $n」「1. $n do Gibraltaru」「2. $n na patrol」'
        new, err = apt.build_row_text('$n', jp, pl, 96)
        self.assertEqual(err, '')
        self.assertEqual(len(new.split('\n')), 4)
        pl_missing = '「Wybor」「1. do Gibraltaru」「2. na patrol」'
        new, err = apt.build_row_text('$n', jp, pl_missing, 96)
        self.assertIsNone(new)
        self.assertIn('token', err)

    def test_normal_dialogue_still_uses_single_outer_pair(self):
        new, err = apt.build_row_text(
            'X', '「普通の台詞」', '「Zwykla kwestia」', 20)
        self.assertEqual(err, '')
        self.assertEqual(new, 'X\n「Zwykla kwestia」')

    def test_builder_marks_menu_limit(self):
        self.assertTrue(btp.scene_limit('X\n' + self.JP, 0).startswith('menu:'))
        self.assertEqual(
            btp.scene_limit('X\n「普通の台詞」', 20), 'do 98 znaków')


if __name__ == '__main__':
    unittest.main()
