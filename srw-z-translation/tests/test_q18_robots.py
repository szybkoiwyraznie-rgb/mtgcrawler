"""Q18: full mech names — COMPDATA pool repack and the name importer.

The real `compdata.bn` is an ignored local input, so the pool tests build a
synthetic record with the same structure (one pool, absolute pointers left
of it, plus the two kinds of "real stray" pointers upstream found on the
pristine disc).  A test against the real record runs only when the file is
present.
"""
from pathlib import Path
import struct
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import compdata_pool as cpool          # noqa: E402
import apply_pl_robots as robots       # noqa: E402

REC_LEN = 0x7FF00
PTR_BASE = 0x1000
STRIDE = 8


def build_record(strings, strays=(), coincidences=(), stray_slots=(5, 9)):
    """A record shaped like COMPDATA: pool at the end, pointers before it.

    Pointers sit on a 8-byte stride with their other half free, which is
    what upstream's stride test needs to recognise a stray as real.
    """
    rec = bytearray(REC_LEN)
    offs, p = [], cpool.POOL_LO
    for s in strings:
        p = (p + 7) // 8 * 8
        rec[p:p + len(s)] = s
        offs.append(p)
        p += len(s) + 16                     # slot wider than the text
    for i, off in enumerate(offs):
        struct.pack_into('<I', rec, PTR_BASE + i * STRIDE,
                         cpool.BASE + off)
    for slot, target in zip(stray_slots, strays):
        # a stray sits INSIDE the pointer table, on its stride, with real
        # pointers either side - that is what makes upstream's stride test
        # call it a REAL pointer (u16 coincidences look identical otherwise)
        struct.pack_into('<I', rec, PTR_BASE + slot * STRIDE,
                         cpool.BASE + target)
    for i, target in enumerate(coincidences):
        struct.pack_into('<I', rec, PTR_BASE + 0x2000 + i * 4,
                         cpool.BASE + target)
    return bytes(rec), offs


def sample():
    names = [b'Mazinger Z', b'Zambot 3', b'Hyaku Shiki', b'Walker Galliar',
             b'Daitarn 3', b'Bial I', b'Gundam Mk-II', b'The O', b'Orguss II']
    names += [b'Unit %02d' % i for i in range(24)]
    return build_record(names)


class EncodeMenuTests(unittest.TestCase):
    def test_plain_ascii_stays_one_byte(self):
        self.assertEqual(robots.encode_menu('Hyaku Shiki'), b'Hyaku Shiki')
        self.assertEqual(robots.encode_menu('The O'), b'The O')

    def test_digits_use_the_half_width_private_code(self):
        out = robots.encode_menu('Zambot 3')
        self.assertEqual(out[:7], b'Zambot ')
        self.assertEqual(out[7:], bytes([0x85, 0x4A]))   # '3' -> atlas glyph

    def test_polish_letters_use_their_private_code(self):
        import json
        glyphs = {g['char']: g['code'] for g in
                  json.loads((PROJECT / 'tools' /
                              'pl_font_codes.json').read_text(
                                  encoding='utf-8'))['glyphs']}
        text = 'Żółć'
        want = b''.join(bytes([glyphs[ch] >> 8, glyphs[ch] & 0xFF])
                        for ch in text)
        self.assertEqual(robots.encode_menu(text), want)
        self.assertEqual(len(robots.encode_menu(text)), 2 * len(text))

    def test_dialogue_bytes_are_not_used_here(self):
        # '<' and '=' are control codes for the menu reader, so Ó/Ś must
        # never be written as the reserved dialogue bytes.
        out = robots.encode_menu('ÓŚ')
        self.assertNotIn(b'<', out)
        self.assertNotIn(b'=', out)

    def test_characters_without_a_glyph_fall_back_to_fullwidth(self):
        out = robots.encode_menu('A:B')
        self.assertEqual(out[:1], b'A')
        self.assertEqual(out[1:3], '：'.encode('cp932'))

    def test_kana_is_refused(self):
        with self.assertRaises(ValueError):
            robots.encode_menu('百式')


class PoolRepackTests(unittest.TestCase):
    def setUp(self):
        self.rec, self.offs = sample()
        # 8 = b'Bial I', a deliberate substring pointer at ' I'
        # 2 = 'Zambot 3', a deliberate pointer into its NUL padding
        start_sub = self.offs[5]
        start_pad = self.offs[1]
        self.rec, self.offs = build_record(
            [b'Mazinger Z', b'Zambot 3', b'Hyaku Shiki', b'Walker Galliar',
             b'Daitarn 3', b'Bial I', b'Gundam Mk-II', b'The O',
             b'Orguss II'] + [b'Unit %02d' % i for i in range(24)],
            strays=(start_sub + 4, start_pad + 10),
            coincidences=(self.offs[3] + 2,))

    def test_analysis_finds_pointers_and_real_strays(self):
        info = cpool.analyze(self.rec)
        self.assertEqual(len(info['entries']), 33)
        self.assertEqual(len(info['pointers']), 31)   # 2 slots hold strays
        self.assertEqual(len(info['on_stride']), 2)
        self.assertEqual(len(info['coincidences']), 1)

    def test_growing_a_name_rewrites_every_reference(self):
        target = self.offs[2]                      # 'Hyaku Shiki' slot
        new, plan = cpool.repack(self.rec, {target: b'Hyaku Shiki Gundam'})
        got = {a: t for a, t, _l in cpool.pool_mod.entries(new)}
        self.assertEqual(got[plan['remap'][target]], b'Hyaku Shiki Gundam')
        self.assertEqual(len(new), len(self.rec))
        self.assertGreater(plan['free'], 0)

    def test_substring_pointer_still_reads_its_substring(self):
        target = self.offs[5]                      # 'Bial I'
        new, plan = cpool.repack(self.rec, {target: b'Bial I Custom'})
        word = PTR_BASE + 5 * STRIDE               # first stray = substring
        off = plan['stray_map'][word]
        text = new[off:new.index(b'\x00', off)]
        # the cut point survives: the same 4-byte offset into the new text
        self.assertEqual(text, b' I Custom')

    def test_padding_pointer_reads_as_empty(self):
        new, plan = cpool.repack(self.rec, {self.offs[2]: b'Z Gundam'})
        pad_word = PTR_BASE + 9 * STRIDE           # second stray = padding
        target = plan['stray_map'][pad_word]
        self.assertEqual(new[target:target + 1], b'\x00')

    def test_repack_is_idempotent_for_unchanged_text(self):
        new, plan = cpool.repack(self.rec, {})
        self.assertLessEqual(plan['end'], cpool.POOL_HI)
        again, _plan2 = cpool.repack(new, {})
        self.assertEqual(again, new)

    def test_over_budget_grows_the_record_instead_of_refusing(self):
        # A replacement that outgrows the pool region GROWS the record past
        # POOL_HI (reindexed, never dropped) instead of refusing.
        new, plan = cpool.repack(
            self.rec, {self.offs[0]: b'X' * (cpool.POOL_HI - cpool.POOL_LO)})
        self.assertGreater(plan['end'], cpool.POOL_HI)
        self.assertGreater(len(new), len(self.rec))

    def test_offset_that_is_not_a_string_start_is_refused(self):
        with self.assertRaises(cpool.PoolError):
            cpool.repack(self.rec, {self.offs[0] + 3: b'X'})

    def test_nul_in_the_replacement_is_refused(self):
        with self.assertRaises(cpool.PoolError):
            cpool.repack(self.rec, {self.offs[0]: b'Ma\x00zinger'})

    def test_substring_pointer_degrades_to_empty_when_text_gets_shorter(self):
        # When the Polish text is shorter than the substring offset, the
        # reference degrades to the (empty) tail instead of refusing the
        # build — the translation is still placed in full.
        new, plan = cpool.repack(self.rec, {self.offs[5]: b'Bial'})
        word = PTR_BASE + 5 * STRIDE               # first stray = substring
        off = plan['stray_map'][word]
        self.assertEqual(new[off:off + 1], b'\x00')   # reads as empty

    def test_coincidence_words_are_not_touched(self):
        new, _plan = cpool.repack(self.rec, {self.offs[2]: b'Z Gundam'})
        pos = PTR_BASE + 0x2000
        self.assertEqual(new[pos:pos + 4], self.rec[pos:pos + 4])


class ShippedPackageTests(unittest.TestCase):
    """The delivered package must already promise full mech names."""

    PACKAGE = PROJECT / 'build' / 'plik_dla_tlumacza.zip'

    @unittest.skipUnless(PACKAGE.exists(), 'package not built')
    def test_every_robot_name_has_the_full_name_budget(self):
        import io
        import zipfile
        import build_translator_package as btp
        with zipfile.ZipFile(self.PACKAGE) as outer:
            with zipfile.ZipFile(io.BytesIO(outer.read('widoki.zip'))) as zf:
                text = zf.read('03_roboty.md').decode('utf-8')
        blocks, cur = [], []
        for line in text.split('\n'):
            if line[:1].isdigit() and '. [' in line:
                if cur:
                    blocks.append(cur)
                cur = [line]
            elif cur:
                cur.append(line)
        if cur:
            blocks.append(cur)
        robots = [b for b in blocks if b[0].endswith('[Robot]')]
        self.assertEqual(len(robots), 336)
        want = '   limit: ' + btp.mech_name_limit_text()
        for block in robots:
            self.assertIn(want, block, block[0])
        self.assertNotIn('miejsce nazwy w puli gry', text)

    @unittest.skipUnless(PACKAGE.exists(), 'package not built')
    def test_header_explains_that_storage_is_repacked(self):
        import io
        import zipfile
        with zipfile.ZipFile(self.PACKAGE) as outer:
            with zipfile.ZipFile(io.BytesIO(outer.read('widoki.zip'))) as zf:
                text = zf.read('03_roboty.md').decode('utf-8')
        self.assertIn('pełna polska nazwa, nie skrót', text)


class RealRecordTests(unittest.TestCase):
    """Runs only where the owner's compdata.bn is present (ignored local/)."""

    PATH = PROJECT / 'local' / 'inputs' / 'data' / 'compdata.bn'

    @unittest.skipUnless(PATH.exists(), 'no local compdata.bn')
    def test_pool_can_be_repacked_without_changes(self):
        rec = robots.load_record(self.PATH)
        new, plan = cpool.repack(rec, {})
        self.assertEqual(len(new), len(rec))
        self.assertGreater(plan['free'], 0)
        # The Drive compdata.bn measures 8,848 B of free reserve after the
        # pool end (pool 0x61680-0x7ff00, end 0x7dc70, slack 116,208).  The
        # repack must preserve that real reserve exactly — see LIMITY_Z.md.
        self.assertEqual(plan['free'], 8848)


if __name__ == '__main__':
    unittest.main()
