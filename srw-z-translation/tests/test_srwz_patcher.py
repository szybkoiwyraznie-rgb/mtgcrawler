"""Testy patchera SRW Z i Czytanek, które nie potrzebują plików gry."""
from __future__ import annotations

import json
import re
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT / 'tools'), str(PROJECT / 'vendor/retro-trans/tools')]

import build_czytanki as czytanki                                     # noqa: E402
import importuj_zwrotke as zwrotka                                     # noqa: E402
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
        data = font.ATLAS.read_bytes()
        self.assertEqual(len(data), 96 * 72)
        for i in range(96):
            for y in range(24):
                w = int.from_bytes(data[i * 72 + y * 3:i * 72 + y * 3 + 3], 'big')
                self.assertEqual((w >> 22) & 3, 0, (i, y))

    def test_narracja_prologu_kodowanie_viewera(self):
        """Crawl ma czcionkę 24 px; każda litera idzie 2-bajtowym kodem MENU
        atlasu (jak v1.6). Wariant v1.7 (ASCII 1 bajtem + polskie bajtem
        DIALOG_PL + padding do rozmiaru JP) właściciel zgłosił jako dużo
        gorszy w PCSX2, więc v1.8 wraca do kodów MENU."""
        data = font.encode_pros('Era zwana Universal Century.')
        self.assertNotIn(ord('E'), data)
        self.assertNotIn(ord('.'), data)
        self.assertEqual(font.decode(data), 'Era zwana Universal Century.')
        self.assertGreater(len(data), len('Era zwana Universal Century.'))
        self.assertIn(font.MENU['ó'], font.encode_pros('ó'))
        self.assertIn(font.MENU['Ś'], font.encode_pros('Ś'))

    def test_pen1_blita_stockowy(self):
        """Pen-1 blita (0x13AAE8) zostaje stockowy: próba hooka ADV2 (v1.9)
        zmasakrowała czcionki w scenach i scrollu (raport właściciela,
        screenshot) — halving advance alokatora slotów rozjeżdża sampling
        w naszym pipeline stamp/FHOOK. Do ponownej próby dopiero po analizie
        pętli flush blita."""
        elf = PROJECT.parent / 'google_drive' / 'SLPS_258.87'
        if not elf.is_file():
            self.skipTest('brak SLPS_258.87')
        out = font.patch_elf(elf.read_bytes())
        phoff, phnum = struct.unpack_from('<I', out, 28)[0], struct.unpack_from('<H', out, 44)[0]
        def off(va):
            for k in range(phnum):
                o = phoff + 32 * k
                t, of, v, _, fsz = struct.unpack_from('<5I', out, o)
                if t == 1 and fsz and v <= va < v + fsz:
                    return of + va - v
            raise AssertionError(hex(va))
        w = struct.unpack_from('<I', out, off(0x13AAE8))[0]
        self.assertEqual(w, 0x24420018)   # stock: addiu v0, v0, 0x18 (bez hooka)

    def test_flip_i_wrap_cache_hookowane(self):
        """v1.11: flip strony cache (0x13AAB4) wymuszony na stronę A i wrap
        piór przy wyczerpaniu cache (0x13AA2C) — oba hooki celują w cave,
        przed MHOOKiem, w kolejności flip < wrap."""
        elf = PROJECT.parent / 'google_drive' / 'SLPS_258.87'
        if not elf.is_file():
            self.skipTest('brak SLPS_258.87')
        out = font.patch_elf(elf.read_bytes())
        phoff, phnum = struct.unpack_from('<I', out, 28)[0], struct.unpack_from('<H', out, 44)[0]
        def off(va):
            for k in range(phnum):
                o = phoff + 32 * k
                t, of, v, _, fsz = struct.unpack_from('<5I', out, o)
                if t == 1 and fsz and v <= va < v + fsz:
                    return of + va - v
            raise AssertionError(hex(va))
        def jal_target(va, op=None):
            w = struct.unpack_from('<I', out, off(va))[0]
            if op is not None:
                self.assertEqual(w >> 26, op)
            return (w & 0x03FFFFFF) << 2
        flip = jal_target(font.FLIP_SITE, 3)      # jalx (konwencja hooków blita)
        wrap = jal_target(font.WRAP_SITE, 3)
        mhook = jal_target(0x13A7A0)              # M_SITE w patch_hwfont (jal)
        self.assertLess(flip, wrap)
        self.assertLess(wrap, mhook)
        self.assertTrue(0x780000 < flip < 0x790000)

    def test_cache_stempli_bhook(self):
        """v1.12: _bhook stempluje każdy kształt raz (maska bitowa w cave
        CAVE+0x508 + sentynek 0xA7 w bajcie 287 komórki). Bez tego render
        pola narracji (~1800 glifów PL) płaci pełną pętlę stempla 24 wierszy
        za każdy glif — objaw właściciela „linie z coraz większym
        opóźnieniem". Maska nie może kolidować z mhookiem ani sadv."""
        hw = font._load('patch_hwfont')
        code = font._bhook(hw, hw.CAVE + 0x640).bytes_()
        words = [struct.unpack_from('<I', code, i)[0] for i in range(0, len(code), 4)]
        # sentynek: sb t9, -1(t4)  ->  op=0x29, rs=t4(12), rt=t9(25), imm=-1
        self.assertIn((0x28 << 26) | (12 << 21) | (25 << 16) | 0xFFFF, words)  # sb t9, -1(t4)
        # magic maski 0x504C4D31 ładowany jako lui/ori (0x504C, 0x4D31)
        elf = PROJECT.parent / 'google_drive' / 'SLPS_258.87'
        if not elf.is_file():
            self.skipTest('brak SLPS_258.87')
        out = font.patch_elf(elf.read_bytes())
        phoff, phnum = struct.unpack_from('<I', out, 28)[0], struct.unpack_from('<H', out, 44)[0]
        def off(va):
            for k in range(phnum):
                o = phoff + 32 * k
                t, o_, v, _, fsz = struct.unpack_from('<5I', out, o)
                if t == 1 and fsz and v <= va < v + fsz:
                    return o_ + va - v
            raise AssertionError(hex(va))
        maska = hw.CAVE + 0x508
        self.assertEqual(out[off(maska):off(maska) + 28], bytes(28))
        mhook = font._mhook(hw, hw.CAVE + 0x490).bytes_()
        self.assertLessEqual(hw.CAVE + 0x490 + len(mhook), maska)   # maska za mhookiem

    def test_bhook_przywraca_at(self):
        """v1.13: _bhook musi oddać $at = 0x70000000.

        Kod blita po powrocie z BHOOK czyta pióro spod $at: 0x13AB70
        ``lh a0, 0x30(at)`` (bazę ustawia ``lui at, 0x7000`` z 0x13AB44).
        Cache stempli z v1.12 używa $at jako rejestru pomocniczego (Asm nie ma
        sllv) i zostawiał w nim 2 — gra czytałaby wtedy pióro z 0x32 zamiast
        z 0x70000030. Wykryte emulacją MIPS; v1.12 nigdy nie była testowana
        przez właściciela w PCSX2.
        """
        hw = font._load('patch_hwfont')
        code = font._bhook(hw, hw.CAVE + 0x640).bytes_()
        words = [struct.unpack_from('<I', code, i)[0] for i in range(0, len(code), 4)]
        # $at jest w ogóle używany (maska stempli) — czyli przywrócenie ma sens
        self.assertTrue(any(((w >> 26) == 0x0F) and ((w >> 16) & 31) == 1 for w in words))
        # koniec wspólnej ścieżki: jr ra ; lui at, 0x7000 (delay slot)
        jr = (0 << 26) | (31 << 21) | (0 << 16) | (0 << 11) | (0 << 6) | 8
        lui_at = (0x0F << 26) | (0 << 21) | (1 << 16) | 0x7000
        end = len(words) - 2
        self.assertEqual(words[end], jr)
        self.assertEqual(words[end + 1], lui_at)

    def test_bhook_at_emulacja(self):
        """Ta sama umowa sprawdzona emulacją MIPS (unicorn, jeśli zainstalowany)."""
        try:
            from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UcError
            from unicorn.mips_const import (UC_MIPS_REG_AT, UC_MIPS_REG_S0, UC_MIPS_REG_S1,
                                            UC_MIPS_REG_SP, UC_MIPS_REG_RA)
        except ImportError:
            self.skipTest('brak modułu unicorn')
        hw = font._load('patch_hwfont')
        code = font._bhook(hw, hw.CAVE + 0x640).bytes_()
        code_addr, stack, scratch, fontdata, espad = 0x100000, 0x7FFF0000, 0x70000000, 0x20000000, 0x30000000
        for glyph in (hw.HW_BASE + 1, 0x8640, 0x824F):        # litera, spacja, znak obcy
            mu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_LITTLE_ENDIAN)
            mu.mem_map(code_addr, 0x10000); mu.mem_write(code_addr, code)
            mu.mem_map(stack - 0x10000, 0x20000); mu.reg_write(UC_MIPS_REG_SP, stack)
            mu.mem_map(scratch, 0x10000)
            mu.mem_write(scratch + 0x60, struct.pack('<H', glyph))
            mu.mem_write(scratch + 0x2c, struct.pack('<h', 40))
            mu.mem_map(fontdata, 0x200000)
            mu.mem_map(hw.FONTPTR & ~0xFFF, 0x1000)
            mu.mem_write(hw.FONTPTR, struct.pack('<I', fontdata))
            mu.mem_map(espad, 0x2000); mu.mem_map(hw.CAVE & ~0xFFF, 0x4000)
            mu.mem_map(0x0, 0x10000); mu.mem_map(0x1F0000, 0x1000)
            mu.reg_write(UC_MIPS_REG_S0, espad); mu.reg_write(UC_MIPS_REG_S1, espad + 0x100)
            mu.reg_write(UC_MIPS_REG_AT, 0x70000000); mu.reg_write(UC_MIPS_REG_RA, 0x1F0000)
            mu.emu_start(code_addr, 0x1F0000, count=5000000)
            self.assertEqual(mu.reg_read(UC_MIPS_REG_AT), 0x70000000, hex(glyph))


class NarracjaPrologu(unittest.TestCase):
    def test_przelamanie_dokladnie_jak_jp(self):
        """Widok paginuje po nowych liniach: PL ma dokładnie linie JP (puste
        i wcięte w tych samych pozycjach) i żadna linia nie przekracza
        budżetu pola, bo szersza miękko się zawija i rozsynchronizowuje scroll."""
        jp = '\u3000一二三四\n\u3000\n\u3000五六七八九'      # 3 linie, budżet 10 kolumn
        out = build._pros_reflow('Ala ma kota', build._pros_slots([jp]))
        self.assertIsNotNone(out)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[1], '\u3000')                   # pusta linia JP = pusta linia PL
        self.assertTrue(out[0].startswith('\u3000'))         # wcięcia w pozycjach JP
        self.assertTrue(out[2].startswith('\u3000'))
        self.assertTrue(all(build.cols(x) <= 10 for x in out))

    def test_przelamanie_odrzuca_tekst_nie_mieszczacy_sie(self):
        slots = build._pros_slots(['一二三'])                # jedna linia, budżet 6 kolumn
        self.assertIsNone(build._pros_reflow('długie słowo które nie wejdzie', slots))

    def test_pola_narracji_miesza_sie_jak_jp(self):
        path = PROJECT.parent / 'google_drive' / 'MtV_ProS.BIN'
        if not path.is_file():
            self.skipTest('brak MtV_ProS.BIN')
        from srwz_views import Views
        rep = {'liczby': {}}
        arc = build.build_pros(path.read_bytes(), Views(PROJECT / 'translations' / 'pl3' / 'widoki'), rep)
        # Wszystkie 28 pól po polsku (żadne nie zostaje po japońsku);
        # pola rosną (kodowanie MENU, jak v1.6). Rec7 i rec11 pola 1-2
        # zostały skrócone w tłumaczeniu 2027-01-01.
        self.assertFalse(rep.get('pros_nie_miesci'))
        rec = arc.new[0]
        self.assertEqual(struct.unpack_from('<I', rec, 12)[0], len(rec) - 32)
        j = rec.find(b'rawt')
        size = struct.unpack_from('<I', rec, j + 4)[0]
        self.assertGreater(size, 1489)   # pole rec1 rośnie po kodowaniu MENU
        self.assertEqual(rec[j + 8 + size:j + 12 + size], b'scrl')
        t = rec.rfind(b'text', 0, j)
        tend = t + 8 + struct.unpack_from('<I', rec, t + 4)[0]
        self.assertEqual(rec[tend:tend + 4], b'bgm_')
        # Każde pole: dokładnie tyle linii PL co JP i żadna linia ponad budżet JP.
        def fields(buf, decode):
            out, pos = [], 0
            while (k := buf.find(b'rawt', pos)) >= 0:
                sz = struct.unpack_from('<I', buf, k + 4)[0]
                out.append(buf[k + 8:k + 8 + sz])
                pos = k + 8 + sz
            return out
        for orig, new in zip(arc.recs, [arc.new.get(i, r) for i, r in enumerate(arc.recs)]):
            for jp_b, pl_b in zip(fields(orig, None), fields(new, None)):
                self.assertNotEqual(jp_b, pl_b)   # żadne pole nie zostaje po japońsku
                jp, pl = jp_b.decode('cp932'), font.decode(pl_b)
                self.assertEqual(pl.count('\n'), jp.count('\n'))
                cap = max(build.cols(y) for y in jp.split('\n'))
                self.assertTrue(all(build.cols(x) <= cap for x in pl.split('\n')))
        # Podróż scrolla (modi 10) odpowiada liczbie linii PL i wysokości clipa.
        s = rec.find(b'scrl')
        m = rec.find(b'modi', s)
        while struct.unpack_from('<H', rec, m + 4)[0] != 10:
            m = rec.find(b'modi', m + 4)
        clip_h = struct.unpack_from('<h', rec, rec.find(b'clip', m) + 10)[0]
        pl_lines = font.decode(rec[j + 8:j + 8 + size]).count('\n') + 1
        self.assertEqual(struct.unpack_from('<i', rec, m + 10)[0], -(pl_lines * 12 + clip_h))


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
        self.assertIn('translation/widoki/14_brakujace.md', a)

    def test_paczka_nie_nadpisuje_wersji(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'srw-z-translation-pl-v1.0.zip').write_bytes(b'x')
            argv, sys.argv = sys.argv, ['x', '--out', t, '--version', '1.0']
            try:
                with self.assertRaises(SystemExit):
                    paczka.main()
            finally:
                sys.argv = argv


class Zwrotka(unittest.TestCase):
    STARE = '# P\n\n1. [Dialog]\n   JP: 「あ」\n   PL: Stare\n\n2. [Dialog]\n   JP: 「い」\n   PL: Skrót\n'

    def polacz(self, nowe, fixes=()):
        return zwrotka.merge('x.md', nowe, self.STARE, dict(fixes), dict.fromkeys(('nowe', 'zmienione', 'z obecnego', 'poprawki'), 0))

    def test_puste_pole_bierze_obecny_tekst(self):
        out = self.polacz(self.STARE.replace('PL: Stare', 'PL:').replace('Skrót', 'Nowe'))
        self.assertIn('PL: Stare\n', out)
        self.assertIn('PL: Nowe\n', out)

    def test_poprawka_przezywa_zwrotke_na_starej_paczce(self):
        fix = {('x.md', '「い」'): dict(bylo='Długie', jest='Skrót')}
        self.assertEqual(self.polacz(self.STARE.replace('Skrót', 'Długie'), fix), self.STARE)

    def test_zmiana_japonskiego_przerywa(self):
        with self.assertRaises(SystemExit):
            self.polacz(self.STARE.replace('あ', 'う'))


class Czytanki(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book, cls.files = czytanki.build('1.0')

    def test_sklad_jak_w_OE(self):
        self.assertEqual(sorted(self.files), ['README.md', 'srwz_mech_catalog_PL.md', 'srwz_mission_deployments.md',
                                              'srwz_pilot_catalog_PL.md', 'srwz_scenariusz_PL.md',
                                              'srwz_system_i_samouczki.md'])

    def test_bez_japonskiego_i_surowych_kodow(self):
        for n, t in self.files.items():
            self.assertIsNone(czytanki.JP.search(t), n)
            self.assertNotRegex(t, r'<-?\d+>|\$[cnfFl]\b|\bNone\b', n)

    def test_wszystkie_kwestie_wydanych_scen(self):
        self.assertEqual(self.book.stat['braki'], 0)
        self.assertEqual(self.book.stat['kwestie'], sum(s['all'] for s in self.book.scenes if s['full']))

    def test_scenariusz_bez_wstawek_technicznych(self):
        t = self.files['srwz_scenariusz_PL.md']
        self.assertNotRegex(t, r'stg_\S+\.bin')
        self.assertNotIn('*Setsuko (prolog)', t)
        self.assertIn('# Teksty systemowe i zapowiedzi', self.files['srwz_system_i_samouczki.md'])
        self.assertNotIn('# Teksty systemowe i zapowiedzi', t)
        self.assertIn('Samouczek', self.files['srwz_system_i_samouczki.md'])

    def test_bohater_setsuko_w_prologu_reszta_rand(self):
        t = self.files['srwz_scenariusz_PL.md']
        prolog = t.split('# Rand, odcinek 1 —', 1)[0]
        self.assertIn('**Setsuko:**', prolog)
        self.assertNotIn('{bohater}', prolog)
        rand1 = t.split('# Rand, odcinek 1 —', 1)[1].split('\n# ', 1)[0]
        self.assertIn('**Rand:**', rand1)
        self.assertNotIn('**Setsuko:**', rand1)

    def test_rand_odc1_to_geraba_nie_aquarion(self):
        """Numery kwestii powtarzają się między scenami; dict po n brał Aquariona z późniejszego odcinka."""
        t = self.files['srwz_scenariusz_PL.md']
        rand1 = t.split('# Rand, odcinek 1 —', 1)[1].split('\n# ', 1)[0]
        self.assertIn('## Narracja otwierająca', rand1)
        spoken = [ln for ln in rand1.split('\n') if ln.startswith('**')]
        self.assertTrue(spoken, rand1[:400])
        self.assertTrue(spoken[0].startswith('**Breaker:**'), spoken[0])
        self.assertIn('Gunleon', rand1)
        self.assertNotIn('**Apollo:**', rand1)
        self.assertNotIn('**Sirius:**', rand1)
        self.assertNotIn('Aquarion', rand1)
        dep = self.files['srwz_mission_deployments.md']
        block = dep.split('### Rand, odcinek 1', 1)[1].split('### Rand, odcinek 2', 1)[0]
        self.assertNotIn('### Samouczek', dep)
        self.assertIn('**Trad 11**', block)
        self.assertIn('**Dugger**', block)
        self.assertIn('**Caprico**', block)
        self.assertIn('**Promeus**', block)
        self.assertIn('Geraba', block)
        self.assertIn('Gunleon', block)
        self.assertIn('**Jednostki gracza:**', block)
        self.assertNotIn('wystawia z hangaru', block)
        self.assertNotIn('**Apollo:**', block)
        self.assertNotIn('W rekordzie sceny:', block)
        self.assertNotIn('wejście', block)
        self.assertNotIn('kluczy:', block)
        self.assertNotRegex(block, r', LV \d')
        cap = re.search(r'^## Caprico\n(.*?)(?=^## [^#]|\Z)', block, re.S | re.M).group(1)
        dug = re.search(r'^## Dugger\n(.*?)(?=^## [^#]|\Z)', block, re.S | re.M).group(1)
        self.assertIn('**Encyklopedia:**', cap)
        self.assertIn('**Encyklopedia:**', dug)
        br = re.search(r'^## Breaker\n(.*?)(?=^## [^#]|\Z)', block, re.S | re.M).group(1)
        self.assertNotIn('**Seria:**', br)
        self.assertNotIn('Invincible Super Man Zambot 3', block)

    def test_mapa_taktyczna_i_dialogi_warunkowe(self):
        t = self.files['srwz_scenariusz_PL.md']
        self.assertIn('### Mapa taktyczna', t)
        self.assertIn('#### Dialogi warunkowe', t)
        self.assertNotIn('\n> **', t)
        first = t.split('# Setsuko, odcinek 1 —', 1)[1].split('\n# ', 1)[0]
        self.assertLess(first.index('### Mapa taktyczna'), first.index('#### Dialogi warunkowe'))
        rand1 = t.split('# Rand, odcinek 1 —', 1)[1].split('\n# ', 1)[0]
        self.assertIn('Dziękujemy', rand1.split('#### Dialogi warunkowe', 1)[1])  # przerywnik po mapie (id 2)
        # krótki wstęp mapy nie jest wrzucany do warunkowych (inaczej sekcja stałaby na starcie bitwy)
        self.assertNotIn('### Mapa taktyczna\n\n#### Dialogi warunkowe', t)
        self.assertNotIn('{bohater}', t)

    def test_otwarcie_z_strumienia_nakladki(self):
        """Typ 17 przed 5 w 0x594f98, nie zgadywanie z liczby bloków 0/2 po mapie."""
        d = self.book.d['sceny']
        self.assertEqual(d['13']['otwarcie'], [15])
        self.assertEqual(d['1']['otwarcie'], [35])
        self.assertEqual(d['33']['otwarcie'], [])
        self.assertEqual(d['13']['zakonczenie'], [7, 8, 9])
        self.assertEqual(d['13']['warunkowe'], [3, 4, 5, 6, 10, 11, 12, 13, 14])
        self.assertNotIn(0, d['13']['warunkowe'])
        self.assertNotIn(2, d['13']['warunkowe'])
        self.assertNotIn(7, d['13']['warunkowe'])

    def test_rand_odc1_bazar_przed_mapa(self):
        """Gra: narracja, Breaker, nagłówek bazaru, Garrod, mapa do rozbiórki, warunkowe, koniec, zejście."""
        t = self.files['srwz_scenariusz_PL.md']
        rand1 = t.split('# Rand, odcinek 1 —', 1)[1].split('\n# ', 1)[0]
        self.assertLess(rand1.index('siostrzyczko'), rand1.index('### Zora, bazar'))
        self.assertLess(rand1.index('### Zora, bazar'), rand1.index('Szanowni państwo'))
        self.assertLess(rand1.index('Szanowni państwo'), rand1.index('### Mapa taktyczna'))
        mapa = rand1.split('### Mapa taktyczna', 1)[1]
        spoken = [ln for ln in mapa.split('\n') if ln.startswith('**')]
        self.assertTrue(spoken[0].startswith('**Geraba:**'), spoken[0])
        wstep, rest = mapa.split('#### Dialogi warunkowe', 1)
        war, kon = rest.split('#### Zakończenie mapy', 1)
        self.assertIn('DO ROZBIÓRKI!!', wstep)
        self.assertNotIn('Ognisty pilot', wstep)
        self.assertNotIn('Kwestie zależne', war)
        self.assertIn('**Garrod:** Ognisty pilot', war)
        self.assertIn('Szlag by to', war)
        self.assertIn('**Garrod:** Licho wie', war)
        self.assertIn('**Rand:** Bieda w kieszeni', war)
        self.assertIn('Uoooooooch', war)
        self.assertNotIn('The Crusher jeden', war)
        self.assertNotIn('Czarny Krzyż Południa', war)
        self.assertIn('The Crusher jeden', kon)
        self.assertLess(kon.index('The Crusher jeden'), kon.index('Czarny Krzyż Południa'))
        self.assertLess(kon.index('Czarny Krzyż Południa'), kon.index('### Koniec mapy taktycznej'))
        self.assertLess(kon.index('### Koniec mapy taktycznej'), kon.index('Dziękujemy'))
        po = [ln for ln in kon.split('### Koniec mapy taktycznej', 1)[1].split('\n') if ln.startswith('**')]
        self.assertTrue(po and po[0].startswith('**Mel:**') and 'Dziękujemy' in po[0], po[:1])
        self.assertNotIn('siostrzyczko', mapa)

    def test_uzbrojenie_wedlug_tablicy_gry(self):
        """Przypisanie „po kolei” myliło się u 395 maszyn; te trzy to wykrywają."""
        by = {}
        for m in self.book.d['mechy']:
            by.setdefault(m['nazwa'], []).append({w[1] for w in m['bron']})
        self.assertTrue(any('ソーラー拳' in w for w in by['ソーラーアクエリオン']))
        self.assertTrue(any('カットバックドロップターン' in w for w in by['ニルヴァーシュ']))
        self.assertFalse(any('カットバックドロップターン' in w for w in by['アクエリオンルナ']))

    def test_dluzszy_opis_ma_pierwszenstwo(self):
        b, old = self.book, self.book.bios
        b.bios = {'krótki': 'Krótko.', 'dużodłuższyopis': 'Dużo dłużej.'}
        try:
            self.assertEqual(b.bio({'CHFN': 'x', 'DSCR': 'krótki', 'DSC2': 'dużo dłuższy opis'}), 'Dużo dłużej.')
            del b.bios['dużodłuższyopis']                     # bez przekładu dłuższej wersji zostaje krótsza
            self.assertEqual(b.bio({'CHFN': 'x', 'DSCR': 'krótki', 'DSC2': 'dużo dłuższy opis'}), 'Krótko.')
        finally:
            b.bios = old
            b.gaps.pop('dłuższe opisy encyklopedii', None)
        self.assertEqual(b.size({'HEIT': '１８．０ｍ', 'WEIT': '２０．０ｔ'}), '**Wysokość:** 18,0 m · **Masa:** 20,0 t')

    def test_generyczni_piloci_bez_serii(self):
        cat = self.files['srwz_pilot_catalog_PL.md']
        self.assertIn('# Bez serii', cat)
        bez = cat.split('# Bez serii', 1)[1]
        self.assertIn('## Breaker', bez)
        zambot = cat.split('# Invincible Super Man Zambot 3', 1)[1].split('\n# ', 1)[0]
        self.assertNotIn('## Breaker', zambot)
        self.assertIn('## Kappei', zambot)

    def test_strony_i_zdolnosci(self):
        rand = self.book.d['sceny']['13']['fale'][0]                  # odcinek 1 Randa: sami wrogowie
        self.assertEqual({q['strona'] for q in rand}, {12})
        self.assertEqual(self.book.d['sceny']['13']['gracz'][0][0][:3], [748, 713, 5])  # Gunleon / Rand
        gun = next(m for m in self.book.d['mechy'] if m['nazwa'] == 'ガンレオン')
        self.assertEqual((gun['czesci'], gun['zdolnosci']['sprzet']), (2, [3]))      # 2 sloty, naprawa
        self.assertIn('**Sojusznicy sterowani przez grę:**', self.files['srwz_mission_deployments.md'])
        self.assertIn('Macierzyste zdolności maszyny', self.files['srwz_mech_catalog_PL.md'])

    def test_tabela_ma_rowne_kolumny(self):
        t = czytanki.table(['A', 'Opis'], '><', [[1, 'słowo ' * 30]], 40).split('\n')
        self.assertEqual(len({len(x) for x in t}), 1)
        self.assertGreater(len(t), 4)


if __name__ == '__main__':
    unittest.main()
