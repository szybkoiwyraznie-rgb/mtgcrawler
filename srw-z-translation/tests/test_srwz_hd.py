"""Testy hd/dane/srwz_hd.py na danych syntetycznych; pliki gry nie są potrzebne."""
import json, struct, sys, unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "hd" / "dane", ROOT / "tools"):
    sys.path.insert(0, str(p))
import srwz_hd as H
import zbuduj_katalog as Z
from srwz_texture import GsLayout, _banlz_module


class Uklad(unittest.TestCase):
    def sprawdz(self, m, bity, w, h, dziel):
        """Zapis PSMCT32 i odczyt PSMT8/PSMT4 liczony niezależnym GsLayout z tools/."""
        u, bl = H.uklad(m, w, h)
        rng = np.random.default_rng(3); src = rng.integers(0, 256, w * h * bity // 8, np.uint8)
        mem = np.zeros(1 << 22, np.uint8); L, C = GsLayout(bity), GsLayout(32)
        y, x = np.mgrid[0:h // dziel, 0:w // 2]
        a = C.pa(x, y, 0, max(1, w // 128)).ravel()
        mem[(a[:, None] * 4 + np.arange(4)).ravel()] = src
        y, x = np.mgrid[0:h, 0:w]; q = L.pa(x, y, 0, w // 64).ravel()
        if bity == 8:
            exp, lin = mem[q], src[u]
        else:
            exp = mem[q >> 1] >> ((q & 1) * 4) & 15
            n = np.empty(src.size * 2, np.uint8); n[::2] = src & 15; n[1::2] = src >> 4; lin = n[u]
        np.testing.assert_array_equal(lin, exp)
        bloki = b"".join(mem[n * 256:n * 256 + 256].tobytes() for n in L.block_numbers(w, h, 0, w // 64))
        s = lin[bl]; s = s if bity == 8 else s[::2] | s[1::2] << 4
        self.assertEqual(s.tobytes(), bloki)

    def test_8bit(self):
        for w, h in ((512, 512), (512, 256), (256, 256)):
            with self.subTest(w=w, h=h): self.sprawdz("sw8", 8, w, h, 2)

    def test_4bit(self):
        self.sprawdz("sw4", 4, 512, 256, 4)


class Kontur(unittest.TestCase):
    def test_x4(self):
        """Model zastąpiony zwykłym powiększeniem: układ, odstęp i odbicia muszą się złożyć z powrotem w ten sam obraz."""
        m = H.Model.__new__(H.Model); m.s = None; m._r = lambda s, x: x.repeat(4, 0).repeat(4, 1)
        rng = np.random.default_rng(1)
        for (h, w), (y0, y1, x0, x1) in [
                ((512, 512), (300, 512, 5, 500)), ((256, 512), (0, 256, 0, 512)), ((256, 256), (0, 256, 10, 200)), ((512, 512), (20, 512, 100, 300)), ((512, 512), (0, 512, 0, 512))]:
            with self.subTest(h=h, w=w, y0=y0):
                a = np.zeros((h, w, 4), np.uint8); a[y0:y1, x0:x1, :3] = rng.integers(0, 256, (y1 - y0, x1 - x0, 3)); a[y0:y1, x0:x1, 3] = 128
                a[y0 + 50:y0 + 60, x0 + 50:x0 + 60, 3] = 0; o = m.x4(a); e = a.repeat(4, 0).repeat(4, 1)
                np.testing.assert_array_equal(o[..., 3], e[..., 3]); v = e[..., 3] > 0; np.testing.assert_array_equal(o[v], e[v])

    def test_pusta(self):
        m = H.Model.__new__(H.Model); self.assertFalse(m.x4(np.zeros((256, 256, 4), np.uint8)).any())


class Format(unittest.TestCase):
    def test_lin4(self):
        u, bl = H.uklad("lin4", 256, 256); self.assertIsNone(u); self.assertEqual(sorted(bl.tolist()), list(range(65536)))

    def test_duzy_kafle(self):
        m = H.Model.__new__(H.Model); m.s = None; m._r = lambda s, x: x.repeat(4, 0).repeat(4, 1)
        a = np.random.default_rng(2).integers(0, 256, (512, 1024, 4), np.uint8); a[..., 3] = 128
        np.testing.assert_array_equal(m.duzy(a), a.repeat(4, 0).repeat(4, 1))

    def test_kafle_tla(self):
        w = [0] * 8 + [2, 0x11440108, 0x80808080, 0]
        d = struct.pack("<12I", *w) + struct.pack("<HHBBBB", 128, 64, 0, 2, 4, 0) + struct.pack("<HHBBBB", 0, 0, 0, 0, 6, 0) + bytes(8)
        ps = [(len(d), 512, 256, 19, 0, 0, 0, 7 * 1024, 3)]
        self.assertEqual(Z.kafle(d, ps), {(2, 4)})

    def test_deskryptory(self):
        q = lambda v, t: struct.pack("<8H", 0, 0, 0, 0, 64, 64, 10, 20) + bytes([0x44, 0x80, v, t])
        self.assertEqual(Z.deskryptory(q(0x02, 4) + q(0x51, 1), [(200, 0, 0, 19, 200, 0, 0, 0, 3)]), {(8, 1, 2), (4, 0, 26)})

    def test_zrzuty(self):
        z = {x for f in ("znane_obrazy.txt", "znane_dodatkowe.txt") for x in (ROOT / "hd" / "dane" / f).read_text("ascii").split()}
        self.assertTrue({"5d73c3644e498ab0", "9d5a4210a3f0754a", "988528f25757fed6", "348abb38caf4d4b0"} <= z)
        self.assertFalse({"1ff6c4c438cf58dd", "a8f61a6e76b130c1", "8648d28b09e4bee5"} & z)


class Karta(unittest.TestCase):
    def karta(self, tryb, f):
        v = H.Vulkan.__new__(H.Vulkan); v.t = H.TRYBY[tryb][0]; v._k = f; return v

    def test_kafle_skladaja_obraz(self):
        x = H.obraz_testowy()
        for t in ("512-fp32", "256-fp32"):
            np.testing.assert_array_equal(self.karta(t, lambda k: k.repeat(4, 0).repeat(4, 1)).run(x), x.repeat(4, 0).repeat(4, 1))

    def test_zly_obraz_przelacza_na_cpu(self):
        m = H.Model.__new__(H.Model); m.cpu = "cpu"; m._cpu = lambda s, x: x.repeat(4, 0).repeat(4, 1)
        m.s = self.karta("256-fp32", lambda k: np.zeros((k.shape[0] * 4, k.shape[1] * 4, 3), np.uint8)); x = H.obraz_testowy()
        np.testing.assert_array_equal(m._r(m.s, x), x.repeat(4, 0).repeat(4, 1)); self.assertEqual(m.s, "cpu")


class Reszta(unittest.TestCase):
    def test_banlz(self):
        b = _banlz_module()
        d = (b"SRWZ" * 40 + bytes(range(256)) + b"\0" * 300) * 3
        r = b._emit_varint(len(d)) + b._emit_varint((8 << 1) | 1) + b._emit_varint(0)
        r += b.compress_stream(d, 1 << 16)
        self.assertEqual(b.decompress_record(r)[0], d)
        self.assertEqual(H.lz(r), d)

    def test_zla_suma_odrzucona(self):
        t = dict(n="1-2-00006653", w=512, h=512, m="sw8", i=512, p=0, pt=16)
        with self.assertRaises(ValueError): H.odczyt(t, bytes(262672))

    def test_katalog(self):
        k = json.loads((ROOT / "hd" / "dane" / "katalog.json").read_text("utf-8"))["tekstury"]
        n = {t["n"] for t in k}
        self.assertEqual((len(k), len(n)), (6457, 6457))
        lista = {l.split()[0][:-4] for l in (ROOT / "docs" / "srwz_replacements_korean_upscaled_lista.txt").read_text("utf-8-sig").splitlines() if ".png" in l}
        brak = set((ROOT / "hd" / "dane" / "brakujace_z_listy.txt").read_text("ascii").split())
        self.assertEqual(lista - n, brak)
        self.assertEqual(len(lista & n), 1883)


if __name__ == "__main__":
    unittest.main()
