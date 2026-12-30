"""Regression test for translator Q15–Q17 (name fields, ＜＞ text, empty PL).

Q15: spirit / skill / mech names are limited by the measured on-screen
     field, not by the JP byte length (docs/LIMITY_Z.md §23).
Q16: fullwidth ＜…＞ is drawn text; only ASCII <NN> / <-N> is game markup.
Q17: an empty `PL:` means "no change" - the JP text stays in the game.
"""
from pathlib import Path
import io
import sys
import unittest
import zipfile

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import build_translator_package as btp  # noqa: E402
import apply_pl_translation as apt  # noqa: E402
import repack_translator_package as rtp  # noqa: E402

PACKAGE = PROJECT / 'build' / 'plik_dla_tlumacza.zip'


class NameFieldTests(unittest.TestCase):
    """Q15 — one flat number per field, printed in `limit:`."""

    def test_spirit_command_gets_the_seven_character_column(self):
        for name in ('愛', '集中', '熱血', 'ひらめき', '魂'):
            self.assertEqual(btp.spirit_name_limit_text(name),
                             'do 7 znaków (komenda ducha — kolumna z '
                             'kosztem SP)')

    def test_pilot_ability_gets_the_ten_character_grid(self):
        for name in ('底力', '援護攻撃', 'カウンター', 'サイズ差補正無視'):
            self.assertEqual(btp.spirit_name_limit_text(name),
                             'do 10 znaków (nazwa umiejętności — siatka '
                             'wyszukiwania)')

    def test_the_number_does_not_depend_on_the_jp_length(self):
        # 2-byte and 16-byte commands both get 7; short and long abilities 10
        self.assertTrue(btp.spirit_name_limit_text('愛').startswith('do 7'))
        self.assertTrue(btp.spirit_name_limit_text('てかげん').startswith('do 7'))
        self.assertTrue(btp.spirit_name_limit_text('極').startswith('do 10'))
        self.assertFalse(hasattr(btp, 'name_limit_chars'),
                         'the per-name ramp is gone (v20)')

    def test_ability_names_in_05_use_the_same_ten(self):
        self.assertEqual(btp.ABILITY_NAME_LIMIT_TEXT,
                         'do 10 znaków (nazwa umiejętności — siatka '
                         'wyszukiwania)')
        self.assertEqual(btp.SPIRIT_COMMAND_LIMIT, 7)
        self.assertEqual(btp.ABILITY_NAME_LIMIT, 10)

    def test_ten_to_fourteen_does_not_fit_a_spirit_command(self):
        self.assertLess(btp.SPIRIT_COMMAND_LIMIT, 10)
        self.assertLessEqual(btp.ABILITY_NAME_LIMIT, 10)

    def test_effect_label_keeps_the_jp_byte_budget(self):
        # 「敵フェイズ回避率＋２０％」 is an effect label, not a name: the
        # unsplit branch keeps the JP byte budget.
        label = '敵フェイズ回避率＋２０％'
        self.assertEqual(btp.view_limit('skills', label),
                         'do 24 znaków (długość oryginału JP w bajtach)')
        self.assertFalse(rtp.is_split_name(
            ['7. [Umiejętność]', '   limit: x', '   JP: ' + label, '   PL:'],
            None))

    def test_split_name_is_recognised_by_its_description_half(self):
        name = ['85. [Umiejętność]', '   limit: x', '   JP: 底力', '   PL:']
        desc = ['86. [Opis umiejętności]', '   umiejętność: 底力',
                '   limit: y', '   JP: ＨＰが少ないほど強い。', '   PL:']
        self.assertTrue(rtp.is_split_name(name, desc))
        self.assertFalse(rtp.is_split_name(desc, None))


class BracketTokenTests(unittest.TestCase):
    """Q16 — ＜…＞ is visible text, ASCII <NN> is the only markup."""

    def test_fullwidth_brackets_are_not_tokens(self):
        self.assertEqual(btp.tokens('すでに＜小改造ゲージ明＞で表示されます。'), [])
        self.assertEqual(btp.tokens('＜小武器改造ゲージ明＞'), [])
        self.assertEqual(btp.tokens('＜設定画面へ＞'), [])

    def test_ascii_icon_markup_is_still_a_token(self):
        self.assertEqual(btp.tokens('<0>を押すとキー操作の一覧'), ['<0>'])
        self.assertEqual(btp.tokens('<-1>ボタンと<-2>ボタン'), ['<-1>', '<-2>'])
        self.assertEqual(btp.tokens('<28>で決定'), ['<28>'])

    def test_token_line_lists_each_token_once(self):
        self.assertEqual(
            btp.token_lines('<28>と<28>、<-5>'),
            ['   tokeny: zachowaj dokładnie: <28>, <-5>'])
        self.assertEqual(btp.token_lines('bez znaczników'), [])

    def test_importer_rejects_a_dropped_bracket_pair(self):
        _new, err = apt.build_row_text(
            '', 'すでに＜小改造ゲージ明＞で表示されます。',
            'już ＜Mały wskaźnik ulepszeń widać.', 120)
        self.assertIn('＜', err)

    def test_importer_accepts_a_translated_bracket_pair(self):
        _new, err = apt.build_row_text(
            '', 'すでに＜小改造ゲージ明＞で表示されます。',
            'już ＜Mały wskaźnik ulepszeń＞ widać.', 120)
        self.assertEqual(err, '')

    def test_importer_rejects_a_lost_icon_token(self):
        _new, err = apt.build_row_text('', '<28>で決定', 'Zatwierdź', 120)
        self.assertIn('<28>', err)


class EmptyPlTests(unittest.TestCase):
    """Q17 — an empty PL: leaves the JP text untouched."""

    MD = (
        '1. [Tekst interfejsu]\n'
        '   limit: do 41 znaków (długość oryginału JP w bajtach)\n'
        '   JP: 戦闘準備にNULLロボット設定はやばいっしょ\n'
        '   PL: \n'
        '\n'
        '2. [Tekst interfejsu]\n'
        '   JP: ページ内のリスト数が設定されてませんYo.\n'
        '   PL: Ustaw liczbę pozycji na stronie.\n'
    )

    def test_empty_pl_is_no_change(self):
        entries = apt.parse_md_pl(self.MD)
        self.assertEqual(len(entries), 2)
        self.assertIsNone(entries[0]['pl'])

    def test_filled_pl_is_kept(self):
        entries = apt.parse_md_pl(self.MD)
        self.assertEqual(entries[1]['pl'], 'Ustaw liczbę pozycji na stronie.')

    def test_only_filled_rows_are_applied(self):
        # main() applies exactly the entries with a non-empty pl
        entries = apt.parse_md_pl(self.MD)
        applied = [e for e in entries if e['pl']]
        self.assertEqual(len(applied), 1)
        self.assertEqual(applied[0]['jp_body'],
                         'ページ内のリスト数が設定されてませんYo.')


class ShippedPackageTests(unittest.TestCase):
    """The delivered zip must match the rules above, byte for byte."""

    @classmethod
    def setUpClass(cls):
        cls.files = {}
        with zipfile.ZipFile(PACKAGE) as outer:
            for inner in ('sceny.zip', 'widoki.zip'):
                with zipfile.ZipFile(io.BytesIO(outer.read(inner))) as zf:
                    for name in zf.namelist():
                        cls.files[inner + '/' + name] = zf.read(name).decode(
                            'utf-8')

    def elements(self, text):
        blocks, current = [], []
        for line in text.split('\n'):
            if line[:1].isdigit() and '. [' in line:
                if current:
                    blocks.append(current)
                current = [line]
            elif current:
                current.append(line)
        if current:
            blocks.append(current)
        return blocks

    def jp_of(self, block):
        parts, inside = [], False
        for line in block:
            if line.startswith('   JP:'):
                parts = [line[len('   JP:'):].strip()]
                inside = True
                continue
            if line.startswith('   tokeny:'):
                inside = False
                continue
            if inside and line.startswith('   ') and line.strip() != 'PL:':
                parts.append(line.strip())
                continue
            inside = False
        return '\n'.join(p for p in parts if p)

    def test_no_fullwidth_bracket_is_announced_as_a_token(self):
        for name, text in self.files.items():
            for line in text.split('\n'):
                if line.startswith('   tokeny:'):
                    self.assertNotIn('＜', line, name)
                    self.assertNotIn('＞', line, name)

    def test_every_element_lists_exactly_its_own_markup(self):
        checked = 0
        for name, text in self.files.items():
            for block in self.elements(text):
                jp = self.jp_of(block)
                if not jp:
                    continue
                listed = [line for line in block if line.startswith('   tokeny:')]
                want = btp.tokens(jp)
                if want:
                    self.assertEqual(len(listed), 1, name + ': ' + block[0])
                    self.assertEqual(
                        [t.strip() for t in
                         listed[0].split('dokładnie: ', 1)[1].split(',')],
                        want, name + ': ' + block[0])
                else:
                    self.assertEqual(listed, [], name + ': ' + block[0])
                checked += 1
        self.assertGreater(checked, 100000)

    def test_spirit_names_carry_the_measured_field_limit(self):
        text = self.files['widoki.zip/06_spirity.md']
        spirits = [b for b in self.elements(text) if b[0].endswith('[Spirit]')]
        # 26 pilot abilities + the spirit commands; v21 added the nine the
        # old loader dropped (Q19 / LIMITY_Z §26)
        self.assertEqual(len(spirits), 71)
        commands = abilities = 0
        for block in spirits:
            jp = self.jp_of(block)
            want = btp.spirit_name_limit_text(jp)
            self.assertIn('   limit: ' + want, block, jp)
            if jp in btp.SPIRIT_COMMAND_NAMES:
                commands += 1
            else:
                abilities += 1
        self.assertEqual((commands, abilities), (35, 36))

    def test_spirit_band_strings_say_leave_it_empty(self):
        text = self.files['widoki.zip/05_umiejetnosci.md']
        for block in self.elements(text):
            jp = self.jp_of(block)
            if jp and btp.is_spirit_strip(jp):
                self.assertIn('   limit: ' + btp.SPIRIT_STRIP_LIMIT, block,
                              block[0])

    def test_element_count_includes_the_complete_pros_narration(self):
        self.assertEqual(
            sum(1 for t in self.files.values()
                for line in t.split('\n') if line == '   PL:'),
            68220 + 29584)

    def test_correction_pass_is_idempotent(self):
        # v25 still contains the old damaged 02 header.  The first pass is
        # allowed to repair it; every subsequent pass must be a no-op.
        for name, text in self.files.items():
            member = name.split('/', 1)[1]
            corrected = rtp.fix_file(member, text)[0]
            if member != '02_cytaty_bitewne.md':
                self.assertEqual(corrected, text, name)
            self.assertEqual(rtp.fix_file(member, corrected)[0], corrected,
                             name)


if __name__ == '__main__':
    unittest.main()
