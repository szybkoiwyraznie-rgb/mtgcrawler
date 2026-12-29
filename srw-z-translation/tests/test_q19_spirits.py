"""Q19: the spirit section is read from the ELF record table, not guessed.

Background: the v20 package shipped 10 of the game's spirit commands.  The
cause was not missing data - it was the loader.  `load_spirits()` scanned the
string block and accepted a pair only when the description was multi-line and
the name longer than one character, which is exactly what a spirit command
(根性, 熱血, 魂, 必中, ひらめき ...) is not; the descriptions of the dropped
commands then leaked into `05_umiejetnosci.md` as stray ability rows.

The real source is the record table the game itself reads: VA 0x3FA290,
stride 0x10 = [name_va, kanji_va, desc_va, ?].  These tests pin that down on
synthetic executables (no game files needed) plus the package appender.
"""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import build_translator_package as btp      # noqa: E402
import extract_spirit_table as ex           # noqa: E402
import add_spirits_to_package as add        # noqa: E402


def put(raw, va, text):
    off = va - btp.VBASE + btp.FOFF
    enc = text.encode('cp932') + b'\x00'
    raw[off:off + len(enc)] = enc


def synth_elf(rows):
    """An ELF-shaped buffer with a record table at 0x3FA290.

    `rows` = [(name, kanji, desc)]; the strings go to 0x43xxxx, which is where
    the real table keeps them (the 0x33xxxx block holds the skills instead).
    """
    import struct
    raw = bytearray(0x400000)
    base = btp.SPIRIT_TABLE_VA - btp.VBASE + btp.FOFF
    va = 0x4352E8
    for i, (name, kanji, desc) in enumerate(rows):
        name_va, kanji_va, desc_va = va, 0, 0
        put(raw, va, name)
        va += 0x30
        if kanji:
            kanji_va = va
            put(raw, va, kanji)
            va += 0x10
        desc_va = va
        put(raw, va, desc)
        va += 0x60
        struct.pack_into('<4I', raw, base + i * btp.SPIRIT_TABLE_STRIDE,
                         name_va, kanji_va, desc_va, 0)
    return bytes(raw)


SPIRIT_ROWS = [
    ('熱血', '熱', '一度だけ敵に与えるダメージが２倍になる。'),
    ('必中', '必', '１ターンの間、命中率が１００％になる。'),
    ('魂', '魂', '一度だけ敵に与えるダメージが２．５倍になる。'),
    ('底力', '', 'ＨＰの減少に応じて命中率・回避率が上昇する。'),
]


class SpiritTableTests(unittest.TestCase):
    """The loader reads every row the table has, spirit commands included."""

    def setUp(self):
        self.raw = synth_elf(SPIRIT_ROWS)

    def test_all_rows_are_read(self):
        rows = btp.load_spirit_table(self.raw)
        self.assertEqual([r['name'] for r in rows],
                         [r[0] for r in SPIRIT_ROWS])

    def test_every_table_row_is_a_spirit_command(self):
        # the record table IS the spirit-command list; pilot abilities live
        # in the skills block, so kind is 'spirit' for every row of it
        rows = btp.load_spirit_table(self.raw)
        self.assertEqual({r['kind'] for r in rows}, {'spirit'})
        self.assertEqual({r['name']: r['kanji'] for r in rows}['魂'], '魂')

    def test_descriptions_are_the_jp_originals(self):
        rows = {r['name']: r for r in btp.load_spirit_table(self.raw)}
        self.assertEqual(rows['必中']['text'],
                         '１ターンの間、命中率が１００％になる。')

    def test_one_character_names_are_not_dropped(self):
        # the v19 heuristic skipped these; 魂 is a real spirit command
        self.assertIn('魂', {r['name'] for r in btp.load_spirit_table(self.raw)})

    def test_empty_table_falls_back_and_still_keeps_short_entries(self):
        # no table at all -> the string-block scan must not repeat the v19 bug
        blank = bytearray(0x400000)
        # the skills block is addressed by FILE OFFSET (0x335E50 is an offset,
        # the VA of "底力" is 0x434470) - this is the trap the v21 loader hit
        for off, text in ((0x335E50, '猛烈'),
                          (0x335E70, '一度だけ敵に与えるダメージが３倍になる。')):
            enc = text.encode('cp932') + b'\x00'
            blank[off:off + len(enc)] = enc
        rows = btp._scan_spirit_block(bytes(blank))
        self.assertEqual([(r['name'], r['text']) for r in rows],
                         [('猛烈', '一度だけ敵に与えるダメージが３倍になる。')])

    def test_extractor_writes_the_same_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            slps = Path(tmp) / 'SLPS_258.87'
            slps.write_bytes(self.raw)
            out = Path(tmp) / 'spirit_table.json'
            rc = ex.main([str(slps), '--out', str(out)])
            self.assertEqual(rc, 0)
            payload = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(payload['counts'],
                             {'rows': 4, 'spirit': 4, 'ability': 0})
            self.assertEqual(payload['rows'][1]['name'], '必中')
            self.assertEqual(payload['rows'][1]['kind'], 'spirit')

    def test_extractor_self_test(self):
        self.assertEqual(ex.self_test(), 0)


class RealElfTests(unittest.TestCase):
    """The real boot ELF, when the unpacked ISO has been fetched.

    On Drive: SRW/SRWZ/rozpakowane ISO/ -> SLPS_258.87
    (md5 6789e0507c6180c7253a7984b93885bc).  Skipped when it is not local.
    """

    ELF = PROJECT.parent / 'google_drive' / 'SLPS_258.87'

    def setUp(self):
        if not self.ELF.is_file():
            self.skipTest('SLPS_258.87 not fetched (Drive: SRW/SRWZ/rozpakowane ISO/)')
        self.rows = ex.collect(self.ELF.read_bytes())

    def test_all_35_spirit_commands_are_read(self):
        cmds = [r['name'] for r in self.rows if r['kind'] == 'spirit']
        self.assertEqual(len(cmds), 35)
        for name in ('感応', '必中', '直感', '根性', 'ド根性', '気合', '気迫',
                     '激励', '偵察', '脱力', '信頼', '友情', '絆', '祝福',
                     '応援', '補給', '希望', 'かく乱', '魂', 'ひらめき'):
            self.assertIn(name, cmds)

    def test_table_and_name_list_agree(self):
        cmds = {r['name'] for r in self.rows if r['kind'] == 'spirit'}
        self.assertEqual(cmds, set(btp.SPIRIT_COMMAND_NAMES))

    def test_placeholder_rows_are_dropped(self):
        names = {r['name'] for r in self.rows}
        self.assertNotIn('－－', names)
        self.assertNotIn('？？？？', names)

    def test_alias_entries_do_not_become_abilities(self):
        # 強化人間/人工ニュータイプ/エクステンデッド point at another NAME;
        # without the "description ends with a full stop" test they would ship
        # a name as a description
        names = {r['name'] for r in self.rows}
        self.assertNotIn('強化人間', names)
        self.assertNotIn('人工ニュータイプ', names)
        self.assertNotIn('エクステンデッド', names)

    def test_abilities_are_separate_and_ten_char(self):
        abilities = [r['name'] for r in self.rows if r['kind'] == 'ability']
        self.assertIn('底力', abilities)
        self.assertIn('カウンター', abilities)
        self.assertTrue(all(r['text'].rstrip().endswith('。')
                            for r in self.rows if r['kind'] == 'ability'))


class LimitKindTests(unittest.TestCase):
    """A spirit command gets 7 chars whatever our name list says."""

    def test_kind_from_the_table_wins(self):
        self.assertEqual(btp.spirit_name_limit_text('新コマンド', 'spirit'),
                         btp.SPIRIT_COMMAND_LIMIT_TEXT)
        self.assertEqual(btp.spirit_name_limit_text('熱血', 'ability'),
                         btp.ABILITY_NAME_LIMIT_TEXT)
        self.assertEqual(btp.spirit_name_limit_text('脱力'),
                         btp.SPIRIT_COMMAND_LIMIT_TEXT)

    def test_name_list_is_the_fallback(self):
        self.assertEqual(btp.spirit_name_limit_text('熱血'),
                         btp.SPIRIT_COMMAND_LIMIT_TEXT)


class PackageAppendTests(unittest.TestCase):
    """Appending to the shipped package keeps every existing element."""

    WIDOKI = PROJECT / 'build' / 'plik_dla_tlumacza' / 'widoki.zip'

    def setUp(self):
        if not self.WIDOKI.is_file():
            self.skipTest('package not built')
        self.tmp = tempfile.mkdtemp()
        self.widoki = Path(self.tmp) / 'widoki.zip'
        shutil.copy(self.WIDOKI, self.widoki)
        self.text = add.rtp.read_zip(self.widoki)['06_spirity.md']
        self.json = Path(self.tmp) / 'table.json'
        self.json.write_text(json.dumps({'rows': [
            {'name': '試験甲', 'kanji': '甲', 'kind': 'spirit',
             'text': '一度だけ敵に与えるダメージが３倍になる。'},
            {'name': '試験乙', 'kanji': '', 'kind': 'ability',
             'text': '指定した味方機２体の弾薬とＥＮを全回復する。'},
        ]}, ensure_ascii=False), encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_tool(self):
        argv = ['--json', str(self.json), '--widoki', str(self.widoki),
                '--write']
        old = sys.argv
        sys.argv = ['add_spirits_to_package.py'] + argv
        try:
            return add.main()
        finally:
            sys.argv = old

    def test_append_keeps_existing_elements_and_numbering(self):
        before = add.parse_elements(self.text)
        self.assertEqual(self.run_tool(), 0)
        after_text = add.rtp.read_zip(self.widoki)['06_spirity.md']
        after = add.parse_elements(after_text)
        self.assertGreater(len(after), len(before))
        # every original block survives verbatim, in place
        for old in before:
            self.assertIn('\n'.join(old['lines']).rstrip('\n'), after_text)

    def test_new_row_gets_the_flat_limits(self):
        self.run_tool()
        after_text = add.rtp.read_zip(self.widoki)['06_spirity.md']
        self.assertIn('JP: 試験甲', after_text)
        idx = after_text.index('JP: 試験甲')
        block = after_text[max(0, idx - 200):idx]
        self.assertIn(btp.SPIRIT_COMMAND_LIMIT_TEXT, block)
        idx = after_text.index('JP: 試験乙')
        block = after_text[max(0, idx - 200):idx]
        self.assertIn(btp.ABILITY_NAME_LIMIT_TEXT, block)

    def test_header_count_grows(self):
        before = add.parse_elements(self.text)
        rows_before = sum(1 for b in before if b['label'] == 'Spirit')
        self.run_tool()
        after_text = add.rtp.read_zip(self.widoki)['06_spirity.md']
        after = add.parse_elements(after_text)
        rows_after = sum(1 for b in after if b['label'] == 'Spirit')
        self.assertEqual(rows_after, rows_before + 2)
        self.assertIn(f'{rows_after} spiritów', after_text)

    def test_second_run_is_a_no_op(self):
        self.run_tool()
        once = add.rtp.read_zip(self.widoki)['06_spirity.md']
        self.run_tool()
        twice = add.rtp.read_zip(self.widoki)['06_spirity.md']
        self.assertEqual(once, twice)


class RetireTests(unittest.TestCase):
    """A description that also had a stray 05 row is retired there, not twice."""

    def test_stray_row_gets_a_pointer_and_keeps_its_number(self):
        skills = (
            '# Umiejętności — SRW Z\n\n2 wpisów. x\n\n'
            '1. [Umiejętność]\n   limit: do 40 znaków\n'
            '   JP: 一度だけ敵に与えるダメージが２倍になる。\n   PL:\n\n'
            '2. [Umiejętność]\n   limit: do 20 znaków\n'
            '   JP: 何か別の説明。\n   PL:\n')
        spirits = (
            '# Spirity (duchy) — SRW Z\n\n1 spiritów. x\n\n'
            '1. [Spirit]\n   limit: do 7 znaków\n   JP: 熱血\n   PL:\n\n'
            '2. [Opis spirita]\n   spirit: 熱血\n   limit: do 40 znaków\n'
            '   JP: 一度だけ敵に与えるダメージが２倍になる。\n   PL:\n')
        out, retired = add.retire_skills_rows(skills, spirits)
        self.assertEqual(retired, ['05#1 -> 06_spirity.md#2'])
        self.assertIn('1. [Umiejętność]', out)          # numbering untouched
        self.assertIn('06_spirity.md jako element 2', out)
        self.assertIn('JP: 何か別の説明。', out)
        self.assertEqual(out.count('   PL:'), 1)        # only the real one

    def test_filled_in_row_is_left_alone(self):
        skills = ('# x\n\n1 wpisów. x\n\n1. [Umiejętność]\n'
                  '   JP: 一度だけ敵に与えるダメージが２倍になる。\n'
                  '   PL: Podwaja obrażenia.\n')
        spirits = ('# y\n\n1 spiritów. x\n\n1. [Opis spirita]\n'
                   '   JP: 一度だけ敵に与えるダメージが２倍になる。\n   PL:\n')
        out, retired = add.retire_skills_rows(skills, spirits)
        self.assertEqual(retired, [])
        self.assertIn('PL: Podwaja obrażenia.', out)


if __name__ == '__main__':
    unittest.main()
