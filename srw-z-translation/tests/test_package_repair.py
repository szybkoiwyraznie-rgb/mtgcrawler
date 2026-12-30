"""Regressions for the fresh builder/repack repair (v25 compatibility)."""
from pathlib import Path
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import build_translator_package as btp      # noqa: E402
import extract_spirit_table as ex           # noqa: E402
import repack_translator_package as rtp     # noqa: E402


ELF = PROJECT.parent / 'google_drive' / 'SLPS_258.87'


class SplitLimitTests(unittest.TestCase):
    def test_original_fullwidth_space_keeps_its_byte_budget(self):
        # This is the actual 05 element 290 shape.  present() changes U+3000
        # to ASCII space, but the limit describes the original CP932 string.
        original = 'トライチャージ使用可能\u3000小隊攻撃使用不可'
        normalized = original.replace('\u3000', ' ')
        self.assertIn('do 40 znaków', btp.view_limit('skills', original))
        self.assertIn('do 39 znaków', btp.view_limit('skills', normalized))
        self.assertEqual(
            btp.skill_first_limit(original, False, set()),
            btp.view_limit('skills', original))

    def test_only_real_ability_names_get_the_flat_budget(self):
        self.assertEqual(
            btp.skill_first_limit('底力', False, {'底力'}),
            btp.ABILITY_NAME_LIMIT_TEXT)
        self.assertEqual(
            btp.skill_first_limit('自機のＥＮを全回復', False, {'底力'}),
            btp.view_limit('skills', '自機のＥＮを全回復'))

    def test_spirit_strip_pieces_leave_the_field_empty(self):
        self.assertEqual(
            btp.skill_first_limit('熱魂不鉄', True, set()),
            btp.SPIRIT_STRIP_LIMIT)

    def test_repack_recovers_original_space_for_older_raw_markdown(self):
        original = 'トライチャージ使用可能\u3000小隊攻撃使用不可'
        normalized = original.replace('\u3000', ' ')
        block = ['290. [Umiejętność]',
                 '   limit: do 10 znaków (nazwa umiejętności — siatka)',
                 '   JP: ' + normalized, '   PL:']
        next_block = ['291. [Opis umiejętności]',
                      '   umiejętność: ' + original,
                      '   JP: 援護防御使用可能', '   PL:']
        fixed = rtp.fix_element('05_umiejetnosci.md', block, next_block)
        self.assertIn('   limit: do 40 znaków (długość oryginału JP w bajtach)',
                      fixed)


class QuoteHeaderRepairTests(unittest.TestCase):
    def test_damage_is_removed_and_second_pass_is_a_no_op(self):
        name = '02_cytaty_bitewne.md'
        note = btp.QUOTES_HEADER_NOTE
        limity = 'Limity cytatów test. '
        format_line = 'Format elementu: test.'
        count = '24035 unikalnych cytatów'
        element = ('1. [Cytat (pula gry)]\n'
                   '   JP: 「テスト」\n'
                   '   PL:\n')
        clean = ('# Cytaty bitewne — SRW Z\n\n' + count + '\n' + note + '\n' +
                 limity + '\n' + format_line + '\n\n' + element)
        damaged = (
            '# Cytaty bitewne — SRW Z\n\n' + count + '\n' + note + '\n'
            '` to wymuszony koniec linii\n'
            '`; nawiasy 「」 dokłada narzędzie\n'
            '` to wymuszony koniec linii\n'
            '`; nawiasy 「」 dokłada narzędzie\n' +
            limity + format_line + '\n\n' + element)

        expected = rtp.fix_file(name, clean)[0]
        fixed = rtp.fix_file(name, damaged)[0]
        self.assertEqual(fixed, expected)
        self.assertEqual(rtp.fix_file(name, fixed)[0], fixed)
        header = fixed.split('\n1. [', 1)[0]
        self.assertEqual(header.count(note), 1)
        self.assertFalse(any(line.startswith('`')
                             for line in header.splitlines()))
        self.assertIn('\n' + limity + '\n' + format_line + '\n', fixed)


@unittest.skipUnless(ELF.is_file(), 'SLPS_258.87 not fetched')
class ElfTableAgreementTests(unittest.TestCase):
    def test_builder_and_standalone_extractor_use_the_same_rows(self):
        raw = ELF.read_bytes()
        rows = btp.spirit_rows_from_elf(raw)
        self.assertEqual(rows, ex.collect(raw))
        self.assertEqual(len(rows), 71)
        self.assertEqual(sum(r['kind'] == 'spirit' for r in rows), 35)
        self.assertEqual(sum(r['kind'] == 'ability' for r in rows), 36)
        names = {r['name'] for r in rows}
        self.assertNotIn('強化人間', names)
        self.assertNotIn('人工ニュータイプ', names)


if __name__ == '__main__':
    unittest.main()
