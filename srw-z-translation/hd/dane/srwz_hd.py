# -*- coding: utf-8 -*-
"""SRW Z HD v1.3 - odczyt tekstur prosto z ISO, upscaling x4 i pakiet podmian dla PCSX2.

ISO jest otwierane tylko do odczytu. Każda tekstura jest sprawdzana: suma XXH3 obrazu
i palety musi dać dokładnie tę nazwę, której szuka PCSX2. Bez zgodności nic nie zapisujemy.

Kodowanie (SLPS-25887): rekord BanLZ -> obraz 8/4-bit zapisany jako transfer PSMCT32
(w/2 x h/2 lub w/2 x h/4) -> odczyt przez GS jako PSMT8/PSMT4; paleta CSM1 (T32 lub T16).
"""
import argparse, csv, hashlib, json, os, shutil, struct, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np, xxhash
from PIL import Image
import gs_tables as G

TU = Path(__file__).resolve().parent
MODEL = TU / "RealESRGAN_ANIME_6B_512x512.onnx"
MODEL_SHA = "497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7"

# ---------- ISO ----------
class Iso:
    def __init__(self, p):
        self.f = open(p, "rb"); self.f.seek(16 * 2048); v = self.f.read(2048)
        if v[1:6] != b"CD001": raise SystemExit("To nie jest obraz ISO9660: %s" % p)
        self.d = {}; self._w(*struct.unpack_from("<I4xI", v, 158), "/")
    def _w(self, lba, size, path):
        self.f.seek(lba * 2048); b = self.f.read(size); i = 0
        while i < len(b):
            n = b[i]
            if not n: i = (i // 2048 + 1) * 2048; continue
            e, s = struct.unpack_from("<I4xI", b, i + 2); nm = b[i + 33:i + 33 + b[i + 32]]
            if nm not in (b"\0", b"\1"):
                q = path + nm.decode("latin1").split(";")[0].upper()
                if b[i + 25] & 2: self._w(e, s, q + "/")
                else: self.d[q] = (e, s)
            i += n
    def read(self, name, off=0, n=None):
        e, s = self.d[name]; n = s - off if n is None else n
        self.f.seek(e * 2048 + off); return self.f.read(min(n, s - off))

# ---------- BanLZ ----------
def lz(s):
    i = 0
    def vi(i):
        v = 0
        while True:
            v = v << 7 | s[i]; i += 1
            if v & 1: return v >> 1, i
    t, i = vi(i); f, i = vi(i)
    if not ((1 << ((f >> 1 & 15) + 8)) >= t and f & 0x21 == 1) and f & 0x40: _, i = vi(i)
    _, i = vi(i); o = bytearray()
    while len(o) < t:
        T = s[i]; i += 1; l = T & 15; r = T >> 4
        if not l: l, i = vi(i)
        if not r: r, i = vi(i)
        o += s[i:i + l]; i += l
        if len(o) >= t: break
        for _ in range(r):
            R = s[i]; i += 1; d = R & 15
            if not d & 1:
                while True:
                    d = d << 7 | s[i]; i += 1
                    if d & 1: break
            d = (d >> 1) + 1; L = R >> 4
            if not L: L, i = vi(i)
            L += 1; p = len(o) - d
            if p < 0: raise ValueError("uszkodzony strumień BanLZ")
            if d >= L: o += o[p:p + L]
            else: o += (o[p:] * (L // d + 1))[:L]
            if len(o) >= t: break
    return bytes(o[:t])

# ---------- pamięć GS ----------
_F = {32: (64, 32, 8, 8, G.BLOCK_TABLE_32, G.COLUMN_TABLE_32, 64), 8: (128, 64, 16, 16, G.BLOCK_TABLE_8, G.COLUMN_TABLE_8, 256),
      4: (128, 128, 32, 16, G.BLOCK_TABLE_4, G.COLUMN_TABLE_4, 512)}
def adr(bits, w, h, pages):
    pw, ph, bw, bh, bt, ct, bs = _F[bits]; bt = np.asarray(bt); ct = np.asarray(ct)
    y, x = np.mgrid[0:h, 0:w]
    return ((y // ph * pages + x // pw) * bt.size * bs + bt[y % ph // bh, x % pw // bw].astype(np.int64) * bs + ct[y % bh, x % bw]).ravel()
_C = {}
def uklad(m, w, h):
    """(indeks: piksel -> bajt/półbajt źródła, indeks: strumień bloków -> piksel)"""
    k = (m, w, h)
    if k not in _C:
        b = 4 if m[-1] == "4" else 8; pw, ph, bw, bh, bt, ct, bs = _F[b]; a = adr(b, w, h, max(1, w // pw))
        if m[:3] == "lin": u = None
        else:
            cw, chh = w // 2, h // (4 if b == 4 else 2); c = adr(32, cw, chh, max(1, cw // 64))
            inv = np.full(1 << 22, -1, np.int64); inv[(c[:, None] * 4 + np.arange(4)).ravel()] = np.arange(cw * chh * 4)
            u = inv[a] if b == 8 else inv[a >> 1] * 2 + (a & 1)
        y, x = np.mgrid[0:h // bh, 0:w // bw]; first = a.reshape(h, w)[::bh, ::bw] // bs * bs
        inv = np.full(1 << 23, -1, np.int64); inv[a] = np.arange(w * h)
        _C[k] = (u, inv[(first.ravel()[:, None] + np.arange(bs)).ravel()])
    return _C[k]
I = np.arange(256); CSM = (I & 0xE7) | (I & 8) << 1 | (I & 16) >> 1
h64 = lambda b: "%x" % xxhash.xxh3_64(b).intdigest()

def odczyt(t, d):
    """Zwraca RGBA; rzuca wyjątek, jeśli suma obrazu lub palety nie zgadza się z nazwą."""
    w, h, m = t["w"], t["h"], t["m"]; u, bl = uklad(m, w, h)
    if m[-1] == "4":
        r = np.frombuffer(d, np.uint8, w * h // 2, t["i"]); l = np.empty(w * h, np.uint8); l[::2] = r & 15; l[1::2] = r >> 4
    else: l = np.frombuffer(d, np.uint8, w * h, t["i"])
    if u is not None: l = l[u]
    s = l[bl]; s = (s[::2] | s[1::2] << 4) if m[-1] == "4" else s
    if t["pt"] == 15:  # UI z KVMDATA: 16 kolorów 5551, najstarszy bit = krycie
        v = np.frombuffer(d, "<u2", 16, t["p"]).astype(np.uint32)
        p = np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, (v >> 15) * 128], 1).astype(np.uint8)
    elif m[-1] == "4":
        a = np.frombuffer(d, np.uint8, 128, t["p"]).reshape(32, 4); j = t["j"] * 8; p = np.concatenate([a[j:j + 8], a[16 + j:24 + j]])
    elif t["pt"] == 32: p = np.frombuffer(d, np.uint8, 1024, t["p"]).reshape(256, 4)[CSM]
    else:
        v = np.frombuffer(d, "<u2", 256, t["p"]).astype(np.uint32)[CSM]
        p = np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, np.where(v, 128, 0)], 1).astype(np.uint8)
    q = t["n"].split("-")
    if h64(s.tobytes()) != q[0] or h64(p.tobytes()) != q[1]: raise ValueError("suma kontrolna się nie zgadza")
    return p[l].reshape(h, w, 4)

# ---------- upscaling (wariant D) ----------
TRYBY = {"512-fp16": (512, 1), "256-fp16": (256, 1), "512-fp32": (512, 0), "256-fp32": (256, 0)}
class Vulkan:
    """Ten sam model w formacie ncnn. Kafel 256 px dostaje 32 px otoczenia z każdej strony."""
    def __init__(self, tryb):
        import ncnn
        self.n = ncnn; self.t, fp = TRYBY[tryb]
        if ncnn.get_gpu_count() < 1: raise RuntimeError("brak karty z obsługą Vulkan")
        k = max(range(ncnn.get_gpu_count()), key=lambda i: ncnn.get_gpu_info(i).type() == 0); self.nazwa = ncnn.get_gpu_info(k).device_name()
        self.net = ncnn.Net(); o = self.net.opt; o.use_vulkan_compute = True; o.use_fp16_packed = o.use_fp16_storage = bool(fp); o.use_fp16_arithmetic = False
        self.net.set_vulkan_device(k); m = str(TU / "RealESRGAN_ANIME_6B")
        if self.net.load_param(m + ".param") or self.net.load_model(m + ".bin"): raise RuntimeError("nie udało się wczytać modelu ncnn")
    def _k(self, x):
        e = self.net.create_extractor(); e.input("input", self.n.Mat(np.ascontiguousarray((x.astype(np.float32) / 255).transpose(2, 0, 1))).clone()); r, o = e.extract("output")
        o = np.array(o)
        if r or o.shape != (3, x.shape[0] * 4, x.shape[1] * 4) or not np.isfinite(o).all(): raise RuntimeError("karta zwróciła błędny wynik")
        return np.clip(np.rint(o.transpose(1, 2, 0) * 255), 0, 255).astype(np.uint8)
    def run(self, x):
        t = self.t
        if t >= 512: O = self._k(x)
        else:
            O = np.zeros((2048, 2048, 3), np.uint8)
            for y in range(0, 512, t):
                for z in range(0, 512, t):
                    a, b = max(0, y - 32), max(0, z - 32); q = self._k(x[a:y + t + 32, b:z + t + 32]); O[y * 4:(y + t) * 4, z * 4:(z + t) * 4] = q[(y - a) * 4:(y - a + t) * 4, (z - b) * 4:(z - b + t) * 4]
        m = O.reshape(512, 4, 512, 4, 3).mean((1, 3))  # wynik zmniejszony do oryginału musi go przypominać
        if np.abs(m - x).mean() > 12: raise RuntimeError("karta zwróciła błędny obraz")
        return O

def obraz_testowy():
    y, x = np.mgrid[0:512, 0:512]; a = np.stack([x // 2, y // 2, (x + y) // 4], 2).astype(np.uint8)
    for i in range(24):
        cx, cy, r = 40 + i * 83 % 440, 40 + i * 131 % 440, 12 + i * 7 % 40; d = (x - cx) ** 2 + (y - cy) ** 2
        a[d < r * r] = (i * 53 % 256, i * 97 % 256, i * 29 % 256); a[(d >= r * r) & (d < (r + 2) ** 2)] = 0
    return a

def test_gpu(tryb, plik):
    """Uruchamiane w osobnym procesie: awaria sterownika nie przerywa programu."""
    v = Vulkan(tryb); x = obraz_testowy(); v.run(x); a = time.time(); o = v.run(x); np.savez(plik, o=o, t=time.time() - a, n=v.nazwa)

class Model:
    def __init__(self, wymus=None):
        import onnxruntime as ort
        if hashlib.sha256(MODEL.read_bytes()).hexdigest() != MODEL_SHA: raise SystemExit("Uszkodzony plik modelu.")
        o = ort.SessionOptions(); o.enable_cpu_mem_arena = False; o.enable_mem_pattern = False; o.log_severity_level = 3
        self.cpu = ort.InferenceSession(str(MODEL), o, providers=["CPUExecutionProvider"]); self.s = self.cpu; self.nazwa = "procesor (CPU)"
        if wymus == "cpu": return
        if self.vulkan(): return
        if "DmlExecutionProvider" not in ort.get_available_providers(): return
        try:
            x = np.random.default_rng(1).integers(0, 256, (512, 512, 3), np.uint8); x[:, :] = x[::8, ::8].repeat(8, 0).repeat(8, 1)
            a = time.time(); w1 = self._r(self.cpu, x); tc = time.time() - a
            g = ort.InferenceSession(str(MODEL), o, providers=["DmlExecutionProvider", "CPUExecutionProvider"])
            if "DmlExecutionProvider" not in g.get_providers(): raise RuntimeError("DirectML nie wystartował")  # ONNX Runtime po cichu wraca do CPU
            self._r(g, x)
            a = time.time(); w2 = self._r(g, x); tg = time.time() - a; e = float(np.abs(w1.astype(int) - w2).mean())
            print("Test: CPU %.1f s, karta graficzna %.1f s na obraz, średnia różnica %.2f/255" % (tc, tg, e))
            if e < 1 and tg < tc: self.s = g; self.nazwa = "karta graficzna (DirectML)"
        except Exception as ex: print("Karta graficzna niedostępna, liczę na procesorze (%s)" % str(ex)[:120])
    def vulkan(self):
        try: import ncnn
        except Exception: return False
        x = obraz_testowy(); a = time.time(); w = self._r(self.cpu, x); tc = time.time() - a; dobre = []
        print("Sprawdzam kartę graficzną (Vulkan), to może potrwać kilka minut...", flush=True)
        for t in TRYBY:
            f = os.path.join(tempfile.gettempdir(), "srwz_gpu_%d.npz" % os.getpid())
            try:
                p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--test-gpu", t, f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)
                if p.returncode: print("  %s: nie działa" % t, flush=True); continue
                with np.load(f) as r: d = np.abs(r["o"].astype(int) - w); s = float(r["t"]); n = str(r["n"])
                ok = d.mean() < 0.5 and s < tc; print("  %s: %.1f s, średnia różnica %.3f/255%s" % (t, s, d.mean(), "" if ok else " - odrzucony"), flush=True)
                if ok: dobre.append((s, t, n))
            except (subprocess.TimeoutExpired, OSError, KeyError, ValueError): print("  %s: nie działa" % t, flush=True)
            finally:
                if os.path.exists(f): os.remove(f)
        print("  procesor: %.1f s" % tc, flush=True)
        if not dobre: return False
        _, t, n = min(dobre)
        try: self.s = Vulkan(t)
        except Exception as ex: print("Karta nie wystartowała (%s)" % ex); self.s = self.cpu; return False
        self.nazwa = "karta graficzna %s (Vulkan, %s)" % (n, t); return True
    def _r(self, s, rgb):
        if not isinstance(s, Vulkan): return self._cpu(s, rgb)
        try: return s.run(rgb)
        except Exception as ex:
            print("Karta graficzna zawiodła (%s). Dalej liczę na procesorze." % ex, flush=True); self.s = self.cpu; return self._cpu(self.cpu, rgb)
    @staticmethod
    def _cpu(s, rgb):
        x = (rgb.astype(np.float32) / 255).transpose(2, 0, 1)[None].astype(np.float16)
        return np.clip(np.rint(s.run(None, {s.get_inputs()[0].name: x})[0][0].transpose(1, 2, 0).astype(np.float32) * 255), 0, 255).astype(np.uint8)
    def duzy(self, a, szer=None):
        """Obrazy większe niż 512 px: kafle z zakładką 32 px, z każdego zostaje środek."""
        h, w = a.shape[:2]
        if h <= 512 and w <= 512: return self.x4(a, szer)
        O = np.zeros((h * 4, w * 4, 4), np.uint8); st = lambda n: sorted({min(i, max(0, n - 512)) for i in range(0, max(1, n - 32), 448)})
        for y in st(h):
            for x in st(w):
                k = self.x4(a[y:y + 512, x:x + 512]); y1 = 64 if y else 0; x1 = 64 if x else 0; O[y * 4 + y1:(y + 512) * 4, x * 4 + x1:(x + 512) * 4] = k[y1:, x1:]
        return O
    def x4(self, a, szer=None):
        """Kolor i kontur (alfa) powiększa ten sam model. Gdy się da, oba mieszczą się w jednym przebiegu 512x512."""
        h, w = a.shape[:2]; al = a[..., 3]; mx = int(al.max()); O = np.zeros((h * 4, w * 4, 4), np.uint8)
        if mx:
            y, x = np.where(al); y0, x0 = max(0, y.min() - 4), max(0, x.min() - 4); b = a[y0:y.max() + 5, x0:x.max() + 5]; bh, bw = b.shape[:2]
            g = np.repeat(np.rint(b[..., 3:] * (255 / mx)).astype(np.uint8), 3, 2); rgb = b[..., :3]; jeden = b[..., 3].min() == mx
            pad = lambda t: np.pad(t, ((0, 512 - t.shape[0]), (0, 512 - t.shape[1]), (0, 0)), "reflect")
            r = lambda t: self._r(self.s, pad(t))[:t.shape[0] * 4, :t.shape[1] * 4]
            if jeden: c = r(rgb); k = np.full(c.shape[:2], 255, np.uint8)
            elif bh <= 248 or bw <= 248:
                # Odstęp 2 x 8 px (odbicie brzegu), żeby biały kontur nie zabarwił skrajnych pikseli koloru.
                o = 0 if bh <= 248 else 1; e = lambda t: np.pad(t, [(0, 8) if i == o else (0, 0) for i in range(3)], "reflect")
                q = r(np.concatenate([e(rgb), np.flip(e(g), o)], o)); L = b.shape[o]
                c = q[:L * 4] if o == 0 else q[:, :L * 4]; k = (q[(L + 16) * 4:] if o == 0 else q[:, (L + 16) * 4:]); k = np.flip(k, o).mean(2)
            else: c = r(rgb); k = r(g).mean(2)
            # Model może ruszyć alfę tylko przy krawędzi: wynik mieści się między min. a maks. z sąsiedztwa 3x3 oryginału.
            n = np.stack([np.pad(al, 1, "edge")[i:i + h, j:j + w] for i in range(3) for j in range(3)])[:, y0:y0 + bh, x0:x0 + bw]
            up = lambda t: t.repeat(4, 0).repeat(4, 1)
            k = np.clip(np.rint(k * (mx / 255)), up(n.min(0)), up(n.max(0)))
            O[y0 * 4:(y0 + bh) * 4, x0 * 4:(x0 + bw) * 4] = np.dstack([c, k]).astype(np.uint8)
        if szer:
            size = (szer, round(h * szer / w)); O = np.dstack([np.asarray(Image.fromarray(O[..., :3]).resize(size, Image.LANCZOS)), np.minimum(np.asarray(Image.fromarray(O[..., 3]).resize(size, Image.LANCZOS)), mx)])
        return O

def ze_zrzutow(a, out, gotowe):
    """Tekstury z folderu dumps. Lista znanych obrazów odsiewa napisy dialogów, tła dialogów i inne jednorazowe."""
    znane = {x for f in ("znane_obrazy.txt", "znane_dodatkowe.txt") for x in (TU / f).read_text("ascii").split()}; W = sorted(Path(a.zrzuty).rglob("*.png"), key=lambda p: p.stat().st_mtime)
    if not W: raise SystemExit("Nie ma zrzutów PNG w: %s" % a.zrzuty)
    N = {p.stem: p for p in W if p.stem.split("-")[0] in znane}; T = [p for n, p in N.items() if n not in gotowe][:a.limit]
    print("Zrzutów: %d, znanych statycznych: %d, do zrobienia: %d" % (len(W), len(N), len(T)))
    if not T: return 0
    if a.sprawdz: return 0
    mo = Model("cpu" if a.cpu else None); print("Liczę na: " + mo.nazwa); cel = out / "ze_zrzutow"; cel.mkdir(exist_ok=True); t0 = time.time(); zle = 0
    try:
        for n, p in enumerate(T, 1):
            try:
                with Image.open(p) as im: r = np.asarray(im.convert("RGBA"))
                tmp = cel / (p.stem + ".tmp"); Image.fromarray(mo.duzy(r, a.szerokosc)).save(tmp, "PNG", compress_level=6); os.replace(tmp, cel / p.name)
            except (OSError, ValueError) as ex: zle += 1; print("Pominięto %s: %s" % (p.name, ex))
            if n % 10 == 0 or n == len(T): s = (time.time() - t0) / n; print("%d/%d  %.1f s/szt.  zostało ok. %.1f h" % (n, len(T), s, s * (len(T) - n) / 3600), flush=True)
    except KeyboardInterrupt: print("\nPrzerwane. Uruchom ponownie, a dokończę od tego miejsca."); return 1
    print("Gotowe: %d, pominięte z błędem: %d." % (len(T) - zle, zle)); return 0

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--iso"); ap.add_argument("--wynik", required=True)
    ap.add_argument("--tylko", default="portrety,mechy,cutiny,ui,tla,bitewne"); ap.add_argument("--startowa", action="store_true", help="tylko tekstury z początku gry")
    ap.add_argument("--sprawdz", action="store_true", help="odczyt i sumy kontrolne, bez upscalingu"); ap.add_argument("--oryginaly", action="store_true", help="zapis PNG w oryginalnej rozdzielczości")
    ap.add_argument("--zrzuty", help="folder dumps z PCSX2: przerabia znane statyczne tekstury, m.in. efekty")
    ap.add_argument("--pomin", help="folder replacements: pomija tekstury gotowe w podfolderach srwz_hd*"); ap.add_argument("--szerokosc", type=int); ap.add_argument("--limit", type=int); ap.add_argument("--cpu", action="store_true"); a = ap.parse_args()
    out = Path(a.wynik); out.mkdir(parents=True, exist_ok=True)
    gotowe = {p.stem for k in [out, *(Path(a.pomin).glob("srwz_hd*") if a.pomin else [])] for p in k.rglob("*.png")}
    if a.zrzuty: return ze_zrzutow(a, out, gotowe)
    if not a.iso: raise SystemExit("Podaj --iso albo --zrzuty.")
    k = json.loads((TU / "katalog.json").read_text("utf-8")); iso = Iso(a.iso)
    elf = next((n for n in iso.d if n.startswith("/SLPS_258.87")), None)
    if not elf: raise SystemExit("To nie jest japońskie wydanie SLPS-25887.")
    if hashlib.sha256(iso.read(elf)).hexdigest() != k["elf_sha256"]: print("Uwaga: plik startowy gry jest zmieniony (np. spolszczenie). Tekstury i tak sprawdzam pojedynczo.")
    kat = set(a.tylko.split(",")); T = [t for t in k["tekstury"] if t["c"] in kat and (t["s"] or not a.startowa)][:a.limit]
    sc = lambda t: out / t["c"] / (t["n"] + ".png")
    todo = T if a.sprawdz else [t for t in T if t["n"] not in gotowe]
    print("Tekstur: %d, już gotowych: %d, do zrobienia: %d" % (len(T), len(T) - len(todo), len(todo)))
    mo = None
    if not (a.sprawdz or a.oryginaly) and todo:
        wolne = shutil.disk_usage(out).free / 2**30; potrz = len(todo) * 3 / 1024
        if wolne < potrz + 2: raise SystemExit("Za mało miejsca: wolne %.0f GB, potrzeba ok. %.0f GB." % (wolne, potrz + 2))
        mo = Model("cpu" if a.cpu else None); print("Liczę na: " + mo.nazwa)
    ck = cd = None; ok = 0; zle = []; t0 = time.time()
    try:
        for n, t in enumerate(todo, 1):
            try:
                key = (t["f"], t["o"])
                if key != ck: b = iso.read(t["f"], t["o"], t["l"]); cd = lz(b) if t["z"] else b; ck = key
                r = odczyt(t, cd)
                if not a.sprawdz:
                    p = sc(t); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix(".tmp")
                    Image.fromarray(mo.x4(r, a.szerokosc) if mo else r).save(tmp, "PNG", compress_level=6); os.replace(tmp, p)
                ok += 1
            except (ValueError, IndexError, KeyError) as ex: zle.append((t["n"], t["c"], t["f"], str(ex)))
            if n % (200 if a.sprawdz else 10) == 0 or n == len(todo):
                s = (time.time() - t0) / n; print("%d/%d  %.1f s/szt.  zostało ok. %.1f h" % (n, len(todo), s, s * (len(todo) - n) / 3600), flush=True)
    except KeyboardInterrupt: print("\nPrzerwane. Uruchom ponownie, a dokończę od tego miejsca."); return 1
    if zle:
        with open(out / "bledy.csv", "w", newline="", encoding="utf-8-sig") as f: csv.writer(f, delimiter=";").writerows([("nazwa", "kategoria", "plik", "powod")] + zle)
    print("Gotowe: %d poprawnych, %d błędów." % (ok, len(zle))); return 0
if __name__ == "__main__":
    if sys.argv[1:2] == ["--test-gpu"]: test_gpu(*sys.argv[2:4]); os._exit(0)
    sys.exit(main())
