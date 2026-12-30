# -*- coding: utf-8 -*-
"""Buduje katalog.json od zera: ISO + lista nazw mechów (opcjonalnie ZIP ze zrzutami PCSX2).

Potrzebne tylko do odtworzenia albo rozszerzenia katalogu; samo pobieranie tekstur robi srwz_hd.py.
Użycie: python zbuduj_katalog.py --iso GRA.iso --lista lista.txt [--zrzuty zrzuty.zip] --wynik nowy_katalog.json
"""
import argparse, json, struct, zipfile
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from srwz_hd import Iso, lz, uklad, h64, CSM

ELF = "/SLPS_258.87"; VT1 = "/DATA/VT1.BIN"; KVM = "/KURODATA/KVMDATA.BIN"
SEG = ["/BTL/TRB", "/BTL/TWP", "/BTL/TCI", "/BTL/TBG", "/BTL/TBA", "/BTL/TICI"]; VEFF = "/EFF/VEFF2DX.BIN"

def lz_koniec(s, i):
    """Przechodzi strumień BanLZ bez rozpakowania i zwraca pozycję za nim (None, gdy to nie rekord)."""
    def vi(i):
        v = 0
        while True:
            v = v << 7 | s[i]; i += 1
            if v & 1: return v >> 1, i
    try:
        t, i = vi(i); f, i = vi(i)
        if not 0 < t < 1 << 26: return None
        if not ((1 << ((f >> 1 & 15) + 8)) >= t and f & 0x21 == 1) and f & 0x40: _, i = vi(i)
        _, i = vi(i); o = 0
        while o < t:
            T = s[i]; i += 1; l = T & 15; r = T >> 4
            if not l: l, i = vi(i)
            if not r: r, i = vi(i)
            if not l: return None
            i += l; o += l
            if o >= t: break
            for _ in range(r):
                R = s[i]; i += 1; d = R & 15
                if not d & 1:
                    while True:
                        d = d << 7 | s[i]; i += 1
                        if d & 1: break
                L = R >> 4
                if not L: L, i = vi(i)
                if (d >> 1) + 1 > o: return None
                o += L + 1
                if o >= t: break
        return i
    except IndexError: return None

def tim2(d):
    """Obrazy TIM2 w kolejności: (offset nagłówka, w, h, psm, offset obrazu, rozmiar, offset palety, rozmiar palety, typ palety)."""
    p = 0
    while (p := d.find(b"TIM2", p)) >= 0:
        s = p; p += 4
        if s + 16 > len(d): break
        ver, fmt, n = struct.unpack_from("<BBH", d, s + 4)
        if ver != 4 or fmt or not 1 <= n <= 64: continue
        q = s + 16; out = []
        for _ in range(n):
            if q + 48 > len(d): out = []; break
            tot, cs, im, hd = struct.unpack_from("<IIIH", d, q); mip, ct = d[q + 17], d[q + 18]; w, h = struct.unpack_from("<HH", d, q + 20)
            hd += 48 if mip > 1 else 0; t0, = struct.unpack_from("<Q", d, q + 24)
            if hd < 48 or tot < hd + im + cs or q + tot > len(d) or not (0 < w <= 2048 and 0 < h <= 2048): out = []; break
            out.append((s, w, h, t0 >> 20 & 63, q + hd, im, q + hd + im, cs, ct)); q += tot
        yield from out

def suma(d, m, w, h, i):
    u, b = uklad(m, w, h)
    if m[-1] == "4":
        r = np.frombuffer(d, np.uint8, w * h // 2, i); l = np.empty(w * h, np.uint8); l[::2] = r & 15; l[1::2] = r >> 4; s = (l if u is None else l[u])[b]; s = s[::2] | s[1::2] << 4
    else: l = np.frombuffer(d, np.uint8, w * h, i); s = (l if u is None else l[u])[b]
    return h64(s.tobytes())

def palety(d, ps):
    for *_, b, n, ct in ps:
        if not n or ct != 3: continue
        for u in range(0, n - 1023, 1024): yield 8, h64(np.frombuffer(d, np.uint8, 1024, b + u).reshape(256, 4)[CSM].tobytes()), dict(p=b + u, pt=32)
        a = np.frombuffer(d, np.uint8, n & ~63, b).reshape(-1, 4)
        for k in range(0, len(a) - 31, 32):
            for j in (0, 1):
                g = a[k:k + 32][[*range(j * 8, j * 8 + 8), *range(16 + j * 8, 24 + j * 8)]]; yield 4, h64(g.tobytes()), dict(p=b + k * 4, pt=32, j=j)

def rekordy(iso, f):
    """(nr rekordu, offset, długość, czy spakowany, dane)"""
    d = iso.read(f)
    if f == KVM: yield -1, 0, len(d), 0, d; return
    if f in (VEFF, "/AID_DATA/AIDDATA.BIN", "/DATA/NISVDATA.BIN"):
        p = i = 0
        while p < len(d):
            while p < len(d) and not d[p]: p += 1
            k = lz_koniec(d, p) if p < len(d) else None
            if k is None: return
            yield i, p, k - p, 1, lz(d[p:k]); p = k; i += 1
        return
    s = struct.unpack("<%dI" % (iso.d[f[:-3] + "SEG"][1] // 4), iso.read(f[:-3] + "SEG"))
    for i, a in enumerate(s):
        e = s[i + 1] if i + 1 < len(s) else len(d)
        if e <= a: continue
        if lz_koniec(d[a:e], 0): yield i, a, e - a, 1, lz(d[a:e])
        elif b"TIM2" in d[a:e]: yield i, a, e - a, 0, d[a:e]  # TRICMN nie jest spakowany

def deskryptory(d, ps):
    """Prostokąty animacji (cut-iny, mechy, efekty): zwraca pary (bity 8|4, slot obrazu 0/1, numer palety)."""
    a = bytearray(d)
    for s in {p[0] for p in ps}:
        k = max(max(p[4] + p[5], p[6] + p[7]) for p in ps if p[0] == s); a[s:k] = bytes(k - s)
    n = len(a) // 4 * 4; b = np.frombuffer(bytes(a[:n]), np.uint8).reshape(-1, 4); s = np.frombuffer(bytes(a[:n]), "<u2").reshape(-1, 2).astype(int)
    i = np.where(((b[:, 0] == 0x44) | (b[:, 0] == 0x48)) & (b[:, 1] == 0x80) & (b[:, 3] < 8))[0]; i = i[i >= 2]
    i = i[(s[i - 2] > 0).all(1) & (s[i - 2] + s[i - 1] <= 512).all(1)]
    return {(4 if t & 1 else 8, t >> 2, (v & 7) * 16 + (v >> 3) if t & 1 else v & 7) for v, t in b[i][:, 2:].astype(int).tolist()}

def kafle(d, ps):
    """Tła walk: warstwa = liczba kafli, deskryptor, kolor, 0; kafel = u, v, ?, obraz, paleta, ?. Zwraca pary (obraz, paleta)."""
    e = ps[0][0]; b = np.frombuffer(d[:e // 4 * 4], np.uint8).reshape(-1, 4); S = set()
    for j in np.where(((b[:, 2] == 0x44) | (b[:, 2] == 0x48)) & (b[:, 1] <= 8))[0]:
        if j < 8 or b[j][3] & 0xF0 not in (0, 16) or b[j][3] & 15 not in (1, 2, 4, 8): continue
        n = int(b[j - 1][0]) | int(b[j - 1][1]) << 8
        if j + 3 + 2 * n > len(b): continue
        for q in range(n):
            u, v, _, g, p = struct.unpack_from("<HHBBB", d, (int(j) + 3 + 2 * q) * 4)
            if u < 512 and v < 256 and not (u == v == 0 and p == ps[0][7] // 1024 - 1): S.add((g, p))
    return S

def dodatki(iso, add, elf_zrzuty):
    """Kategorie cutiny, tla i ui oraz sumy wszystkich statycznych obrazów (do trybu --zrzuty)."""
    znane = set(); nz = lambda t, hh, psm, w, h: "%s-%s-%08x" % (t, hh, psm | (w.bit_length() - 1) << 6 | (h.bit_length() - 1) << 10 | 1 << 14)
    for f in [KVM] + [s + ".BIN" for s in SEG] + [VEFF, "/BTL/TRICMN.BIN", "/AID_DATA/AIDDATA.BIN", "/DATA/NISVDATA.BIN"]:
        kat = {"/BTL/TCI.BIN": "cutiny", "/BTL/TBG.BIN": "tla", KVM: "ui", "/BTL/TRICMN.BIN": "ui", "/AID_DATA/AIDDATA.BIN": "ui", "/DATA/NISVDATA.BIN": "ui"}.get(f); wsp = []
        for r, o, l, z, d in rekordy(iso, f):
            ps = list(tim2(d))
            if not ps: continue
            uz = deskryptory(d, ps) if kat == "cutiny" else kafle(d, ps) if kat == "tla" else None; nr = Counter()
            ile = Counter(8 if p[3] == 19 else 4 for p in ps)
            pal = {8: [], 4: []}
            for s, w, h, psm, i, im, b, n, ct in ps:
                if n and ct == 3:
                    a = np.frombuffer(d, np.uint8, n & ~63, b).reshape(-1, 4)
                    if psm == 19: pal[8] += [(s, h64(a[k:k + 256][CSM].tobytes()), dict(p=b + k * 4, pt=32)) for k in range(0, len(a) - 255, 256)]
                    else: pal[4] += [(s, h64(a[k:k + 32][[*range(j * 8, j * 8 + 8), *range(16 + j * 8, 24 + j * 8)]].tobytes()), dict(p=b + k * 4, pt=32, j=j)) for k in range(0, len(a) - 31, 32) for j in (0, 1)]
                elif n and f == KVM:
                    for k in range(0, n - 31, 32):
                        v = np.frombuffer(d, "<u2", 16, b + k).astype(np.uint32); c = np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, (v >> 15) * 128], 1).astype(np.uint8)
                        pal[4].append((s, h64(c.tobytes()), dict(p=b + k, pt=15)))
            ark = [p[0] for p in ps if p[3] == 20]
            for s, w, h, psm, i, im, *_ in ps:
                bit = 8 if psm == 19 else 4; g = nr[bit]; nr[bit] += 1
                if psm not in (19, 20) or w & (w - 1) or h & (h - 1) or w < 128 or im != w * h * bit // 8: continue
                m = ("lin" if f == KVM else "sw") + str(bit); t = suma(d, m, w, h, i); znane.add(t)
                if not kat: continue
                base = dict(f=f, o=o, l=l, i=i, w=w, h=h, m=m, id=r, z=z)
                for k, (s2, hh, e) in enumerate(pal[bit]):
                    if kat == "cutiny": ok = any(x == bit and y == k and (q == g or ile[bit] > 2) for x, q, y in uz)
                    elif kat == "tla": ok = (g, k) in uz
                    else: ok = s2 == s or t + "-" + hh in elf_zrzuty or (f == KVM and bit == 4 and g < 2 and s2 in ark[:3])  # dwa pierwsze arkusze menu pożyczają palety z trzech pierwszych
                    if ok: add(nz(t, hh, psm, w, h), c=kat, **base, **e)
        print(f, "ok", flush=True)
    return znane

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--iso", required=True); ap.add_argument("--lista", required=True); ap.add_argument("--zrzuty"); ap.add_argument("--znane", help="zapisz sumy wszystkich statycznych obrazów"); ap.add_argument("--wynik", required=True); a = ap.parse_args()
    iso = Iso(a.iso); elf = iso.read(ELF); out = {}
    lista = [l.split()[0][:-4] for l in Path(a.lista).read_text("utf-8-sig", errors="replace").splitlines() if ".png" in l]
    chce = defaultdict(list)
    for k in lista:
        q = k.split("-")
        if len(q) == 3: chce[q[0]].append((q[1], k))
    def add(n, **k): out.setdefault(n, dict(n=n, **k))
    g = struct.unpack_from("<15I", elf, 0x2FA100); T = [g[11] + x for x in struct.unpack_from("<2516I", elf, 0x310430)] + [g[12]]; v = iso.read(VT1)
    for i in range(2516):
        d = lz(v[T[i]:T[i + 1]]); c = np.frombuffer(d, "<u2", 256).astype(np.uint32)[CSM]
        p = np.stack([(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3, np.where(c, 128, 0)], 1).astype(np.uint8)
        add("%s-%s-00006653" % (suma(d, "sw8", 512, 512, 512), h64(p.tobytes())), c="portrety", f=VT1, o=T[i], l=T[i + 1] - T[i], i=512, w=512, h=512, m="sw8", p=0, pt=16, id=i, z=1)
    for f in [KVM] + [s + ".BIN" for s in SEG[:5]] + [VEFF, SEG[5] + ".BIN"]:
        for r, o, l, z, d in rekordy(iso, f):
            ps = list(tim2(d)); pl = None
            for _, w, h, psm, i, im, b, *_ in ps:
                if w & (w - 1) or h & (h - 1) or w < 128: continue
                if psm == 19 and im == w * h: m, bit = ("lin8" if f == KVM else "sw8"), 8
                elif psm == 20 and im == w * h // 2 and f != KVM: m, bit = "sw4", 4
                else: continue
                t = suma(d, m, w, h, i); duze = f in (KVM, SEG[5] + ".BIN") and bit == 8
                if t not in chce and not duze: continue
                pl = pl or list(palety(d, ps)); base = dict(f=f, o=o, l=l, i=i, w=w, h=h, m=m, id=r, z=z)
                for cc, nm in chce.get(t, []):
                    e = next((e for bb, hh, e in pl if bb == bit and hh == cc), None)
                    if e: add(nm, c="mechy", **base, **e)
                if duze:
                    bits = "%08x" % (psm | (w.bit_length() - 1) << 6 | (h.bit_length() - 1) << 10 | 1 << 14)
                    for bb, hh, e in pl:
                        if bb == 8 and (f != KVM or e["p"] == b): add("%s-%s-%s" % (t, hh, bits), c="portrety" if f == KVM else "bitewne", **base, **e)
        print(f, len(out), flush=True)
    kol = {"cutiny": 1, "ui": 2, "tla": 3, "portrety": 4, "mechy": 5, "bitewne": 6}
    zr = {Path(n).stem for n in zipfile.ZipFile(a.zrzuty).namelist()} if a.zrzuty else set()
    znane = dodatki(iso, add, {n.rsplit("-", 1)[0] for n in zr}) | {x["n"].split("-")[0] for x in out.values()}
    if a.znane: Path(a.znane).write_text("\n".join(sorted(znane)) + "\n", "ascii")
    for x in out.values(): x["s"] = int(x["n"] in zr)
    t = sorted(out.values(), key=lambda x: (-x["s"], kol[x["c"]], x["f"], x["o"], x["i"]))
    import hashlib
    Path(a.wynik).write_text(json.dumps({"wersja": "1.3", "gra": "SLPS-25887", "elf_sha256": hashlib.sha256(elf).hexdigest(), "tekstury": t}, separators=(",", ":")), "utf-8")
    print("Razem %d: %s; z listy %d/%d" % (len(t), dict(Counter(x["c"] for x in t)), len(set(lista) & set(out)), len(set(lista))))
if __name__ == "__main__": main()
