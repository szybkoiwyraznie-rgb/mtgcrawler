"""Q18/Q19/Q20: name limits are screen numbers, not Japanese slot sizes.

Three things are pinned here.

Q20 - the regression.  `05_umiejetnosci.md` had 51 elements whose "name" was
really the first half of a description sentence (自機のＥＮを全回復,
パイロットの精神状態を数値化したもので、...).  They were labelled
`[Umiejętność]` by a shape test - `[Umiejętność]` followed by
`[Opis umiejętności]` plus a matching `umiejętność:` context - and got the flat
10-character ability-grid budget instead of their JP byte budget.  The fix
keys on the real ability names from `build/spirit_table.json`, so a fragment
can no longer be mistaken for a name.

Q18/Q19 - weapon, item and map names.  Their limits used to be the length of
the JP string in bytes, which is the size of the pool slot, not the field:
剣 and 爪 (2 bytes) became 2-character budgets, i.e. no Polish name at all,
and 月光蝶 (3 characters, 6 bytes) could not become "Moonlight Butterfly".
They now get one measured number per field (weapon 20, item 12, map 24) and a
JP original that is already wider keeps its own byte budget.

The numbers are affordable because the COMPDATA string pool is repacked
(§3 of docs/LIMITY_Z.md): a tight repack of the pristine JP pool leaves
8 848 B free, and the worst-case growth of every name group is checked below.
"""
from pathlib import Path
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import add_spirits_to_package as add        # noqa: E402
import build_translator_package as btp      # noqa: E402
import repack_translator_package as rtp     # noqa: E402

WIDOKI = PROJECT / 'build' / 'plik_dla_tlumacza' / 'widoki.zip'

# Measured on compdata.bn (144 990 B, record 524 032 B, 3 435 pool entries,
# 9 483 pointers, 60 pointer-shaped strays on a table stride):
POOL_HEADROOM = 8848


def jp_bytes(text: str) -> int:
    try:
        return len(text.encode('cp932'))
    except UnicodeEncodeError:
        return len(text)


def limits_of(text: str) -> dict[str, list[int]]:
    """{label: [limit numbers of that label's elements]}."""
    out: dict[str, list[int]] = {}
    for block in add.parse_elements(text):
        for line in block['lines']:
            if line.startswith('   limit: ') and 'do ' in line:
                n = int(line.split('do ', 1)[1].split(' ', 1)[0])
                out.setdefault(block['label'], []).append(n)
    return out


class PackageLimitsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not WIDOKI.is_file():
            raise unittest.SkipTest('package not built')
        cls.files = rtp.read_zip(WIDOKI)

    # ── Q20: prose fragments are not names ──────────────────────────────

    def test_skills_file_has_no_flat_name_budget_left(self):
        text = self.files['05_umiejetnosci.md']
        self.assertNotIn('nazwa umiejętności', text)

    def test_known_sentence_halves_get_their_byte_budget(self):
        blocks = {b['n']: b for b in add.parse_elements(
            self.files['05_umiejetnosci.md'])}
        # the two examples the translator quoted
        for number, expected in ((5, 18), (121, 56)):
            line = [ln for ln in blocks[number]['lines']
                    if 'limit:' in ln][0]
            self.assertEqual(int(line.split('do ')[1].split(' ')[0]),
                             expected, f'element 05#{number}')

    def test_real_ability_names_still_get_the_grid_budget(self):
        names = rtp.ability_names()
        self.assertIn('底力', names)
        self.assertIn('カウンター', names)
        self.assertEqual(len(names), 36)

    def test_shape_alone_does_not_make_a_name(self):
        """The exact pair that used to be misread: fragment + its description."""
        block = ['1. [Umiejętność]', '   limit: do 10 znaków (nazwa...)',
                 '   JP: 自機のＥＮを全回復']
        next_block = ['2. [Opis umiejętności]', '   umiejętność: 自機のＥＮを全回復',
                      '   JP: 何かの説明。']
        self.assertFalse(rtp.is_split_name(block, next_block))
        block = ['1. [Umiejętność]', '   JP: 底力']
        next_block = ['2. [Opis umiejętności]', '   umiejętność: 底力',
                      '   JP: ＨＰの減少に応じて命中率・回避率が上昇する。']
        self.assertTrue(rtp.is_split_name(block, next_block))

    # ── Q18/Q19: one number per name field ──────────────────────────────

    def test_weapon_names_have_the_field_budget(self):
        lims = limits_of(self.files['04_bronie.md'])['Broń']
        self.assertGreaterEqual(min(lims), btp.WEAPON_NAME_LIMIT)
        blocks = {b['n']: b for b in add.parse_elements(
            self.files['04_bronie.md'])}
        for number, jp in ((2849, '剣'), (3033, '爪')):
            self.assertEqual(add.block_jp(blocks[number]), jp)
            line = [ln for ln in blocks[number]['lines'] if 'limit:' in ln][0]
            self.assertEqual(int(line.split('do ')[1].split(' ')[0]),
                             btp.WEAPON_NAME_LIMIT, f'04#{number}')

    def test_item_names_have_the_field_budget(self):
        lims = limits_of(self.files['07_przedmioty.md'])['Przedmiot']
        self.assertGreaterEqual(min(lims), btp.ITEM_NAME_LIMIT)

    def test_map_names_have_the_field_budget(self):
        lims = limits_of(self.files['11_nazwy_map.md'])['Nazwa mapy']
        self.assertGreaterEqual(min(lims), btp.MAP_NAME_LIMIT)

    def test_longer_jp_original_keeps_its_byte_budget(self):
        text = '２２５センチ２連装高エネルギー収束火線砲 ゴットフリートＭｋ７１'
        self.assertEqual(btp.weapon_name_limit_text(text),
                         f'do {jp_bytes(text)} znaków '
                         '(długość oryginału JP w bajtach)')
        self.assertEqual(btp.weapon_name_limit_text('月光蝶'),
                         f'do {btp.WEAPON_NAME_LIMIT} znaków '
                         '(pełna nazwa broni; zapis przepakujemy po naszej stronie)')

    def test_items_group_mixes_parts_and_pilot_names(self):
        """Q19: 195-844 are pilot names in the same pool, not items."""
        blocks = add.parse_elements(self.files['07_przedmioty.md'])
        items = [(b['n'], add.block_jp(b)) for b in blocks
                 if b['label'] == 'Przedmiot']
        pilots = {add.block_jp(b) for b in add.parse_elements(
            self.files['00_postacie.md']) if add.block_jp(b)}
        self.assertEqual(len(items), 1189)
        self.assertEqual(sum(1 for _n, t in items if t in pilots), 318)
        self.assertEqual(sum(1 for _n, t in items if t.endswith('Ｓテキ')), 24)

    # ── the pool pays for it ────────────────────────────────────────────

    def test_worst_case_growth_fits_the_pool_headroom(self):
        def cost(file, label, floor):
            names = {add.block_jp(b) for b in add.parse_elements(self.files[file])
                     if b['label'] == label and add.block_jp(b)}
            return sum(max(0, floor - jp_bytes(n)) for n in names)

        mechs = cost('03_roboty.md', 'Robot', btp.MECH_NAME_LIMIT)
        weapons = cost('04_bronie.md', 'Broń', btp.WEAPON_NAME_LIMIT)
        items = cost('07_przedmioty.md', 'Przedmiot', btp.ITEM_NAME_LIMIT)
        self.assertEqual((mechs, weapons, items), (3201, 2635, 2856))
        self.assertLessEqual(mechs + weapons + items, POOL_HEADROOM)


if __name__ == '__main__':
    unittest.main()
