"""Testy patchera SRW Z i Czytanek, które nie potrzebują plików gry."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT / 'tools'), str(PROJECT / 'vendor/retro-trans/tools')]

import build_czytanki as czytanki                                     # noqa: E402
import build_patcher_zip as paczka                                    # noqa: E402
import srwz_build as build                                            # noqa: E402
import srwz_font as font                                              # noqa: E402
import srwz_views as views                                            # noqa: E402

ZDANIE = 'Zażółć gęślą jaźń, ŚWIĘTY ŻÓŁW! 10:45 (3/4)…'


class Czcionka(unittest.TestCase):
    def test_polskie_znaki_wracaja_z_obu_kodowan(self):
        for encode in (font.encode_dialog, font.encode_menu):
            self.assertEqual(font.decode(encode(ZDANIE)), ZDANIE, encode.__name__)

    def test_menu_bez_bajtow_sterujacych(self):
        data = font.encode_menu('Lv 12: 3,5')
        i = 0
        while i < len(data):
            step = 2 if data[i] >= 0x81 else 1
            self.assertFalse(step == 1 and 0x2E <= data[i] <= 0x3D, hex(data[i]))
            i += step

    def test_brak_glifu_to_blad_a_nie_puste_miejsce(self):
        with self.assertRaises(font.EncodeError):
            font.encode_dialog('ß')

    def test_atlas_ma_miejsce_na_wszystkie_glify(self):
        self.assertLessEqual(len(font.GLYPHS), 96)
        self.assertEqual(len(set(font.CODE.values()) | set(font.MENU.values())), 2 * len(font.GLYPHS))


class Budowa(unittest.TestCase):
    def test_lamanie_nie_przekracza_szerokosci(self):
        lines = build.wrap('Ala ma kota, a kot ma Alę i bardzo długi ogon w paski', 20)
        self.assertTrue(all(build.cols(x) <= 20 for x in lines))
        self.assertEqual(' '.join(lines), 'Ala ma kota, a kot ma Alę i bardzo długi ogon w paski')

    def test_wynik_nigdy_nie_nadpisuje(self):
        with tempfile.TemporaryDirectory() as t:
            a = build.free_name(t, 'SRW_Z_PL_v1.0', '.iso')
            a.write_bytes(b'x')
            self.assertEqual(build.free_name(t, 'SRW_Z_PL_v1.0', '.iso').name, 'SRW_Z_PL_v1.0_2.iso')

    def test_kazda_kwestia_planu_daje_sie_zakodowac(self):
        plan = json.loads((PROJECT / 'translations/pl2/patch-plan.json').read_text(encoding='utf-8'))
        for r in plan['rows']:
            font.encode_dialog(views.brackets('', r['pl']))


class Paczka(unittest.TestCase):
    def test_paczka_jest_pelna_powtarzalna_i_bez_plikow_gry(self):
        a, b = paczka.files('1.0'), paczka.files('1.0')
        self.assertEqual(a, b)
        for n in ('PATCH.bat', 'CZYTAJ_TO.txt', 'tools/srwz_build.py', 'tools/pick_path.py', 'tools/srwz_atlas_pl.bin',
                  'vendor/retro-trans/tools/banlz.py', 'vendor/retro-trans/LICENSE', 'translation/patch-plan.json'):
            self.assertIn(n, a)
        self.assertEqual(sum(n.startswith('translation/widoki/') for n in a),
                         len(list((PROJECT / 'translations/pl2/widoki').glob('*.md'))))
        self.assertTrue(a['PATCH.bat'].isascii())
        self.assertNotIn(b'{WERSJA}', a['CZYTAJ_TO.txt'])

    def test_paczka_nie_nadpisuje_wersji(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'srw-z-translation-pl-v1.0.zip').write_bytes(b'x')
            argv, sys.argv = sys.argv, ['x', '--out', t, '--version', '1.0']
            try:
                with self.assertRaises(SystemExit):
                    paczka.main()
            finally:
                sys.argv = argv


class Czytanki(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book, cls.files = czytanki.build('1.0')

    def test_sklad_jak_w_OE(self):
        self.assertEqual(sorted(self.files), ['README.md', 'srwz_mech_catalog_PL.md', 'srwz_mission_deployments.md',
                                              'srwz_pilot_catalog_PL.md', 'srwz_scenariusz_PL.md'])

    def test_bez_japonskiego_i_surowych_kodow(self):
        for n, t in self.files.items():
            self.assertIsNone(czytanki.JP.search(t), n)
            self.assertNotRegex(t, r'<-?\d+>|\$[cnfFl]\b|\bNone\b', n)

    def test_wszystkie_kwestie_wydanych_scen(self):
        self.assertEqual(self.book.stat['braki'], 0)
        self.assertEqual(self.book.stat['kwestie'], sum(s['all'] for s in self.book.scenes if s['full']))

    def test_uzbrojenie_wedlug_tablicy_gry(self):
        """Przypisanie „po kolei” myliło się u 395 maszyn; te trzy to wykrywają."""
        by = {}
        for m in self.book.d['mechy']:
            by.setdefault(m['nazwa'], []).append({w[1] for w in m['bron']})
        self.assertTrue(any('ソーラー拳' in w for w in by['ソーラーアクエリオン']))
        self.assertTrue(any('カットバックドロップターン' in w for w in by['ニルヴァーシュ']))
        self.assertFalse(any('カットバックドロップターン' in w for w in by['アクエリオンルナ']))

    def test_tabela_ma_rowne_kolumny(self):
        t = czytanki.table(['A', 'Opis'], '><', [[1, 'słowo ' * 30]], 40).split('\n')
        self.assertEqual(len({len(x) for x in t}), 1)
        self.assertGreater(len(t), 4)


if __name__ == '__main__':
    unittest.main()
