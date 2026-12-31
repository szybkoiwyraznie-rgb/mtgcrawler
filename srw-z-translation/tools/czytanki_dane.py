#!/usr/bin/env python3
"""Odczyt danych do Czytanek SRW Z z oryginalnego ISO (tylko do odczytu).

    python tools/czytanki_dane.py --iso "SRWZ.iso"        # -> data/czytanki-dane.json
    python tools/czytanki_dane.py --stage STAGE.BIN       # dopisz indeks dymków do istniejącego json

Wynik to same liczby, japońskie nazwy i numery, bez plików gry. Generator Czytanek
(``build_czytanki.py``) działa potem bez ISO. Układ rekordów zmierzony 2026-12-31
i porównany z ekranami gry (Gunleon, Gundam X Divider, Gachico, Rand, Garrod):

  mech, 68 B od COMPDATA+0x4CAE4: 0 nazwa, 4 HP, 8 EN, 10 celownik, 12 zwrotność,
    14 pancerz, 16 ruch, 17 rozmiar, 32 typ ruchu (1 powietrze, 2 ląd, 4 woda),
    33 cztery rangi terenu, 46 domyślny pilot, 57 seria, 58 wpis encyklopedii
  pilot, 176 B od COMPDATA+0x2160: 74 SP, 75 wręcz, 76 strzał, 77 obrona, 78 technika,
    79 unik, 80 celność, 82 rangi terenu, 95 seria, 96 wpis encyklopedii,
    100 pięć Duchów po 3 B (numer, poziom nauki, koszt), 115 sześć umiejętności po 10 B
    (numer|0x80 i poziomy, od których rośnie)
  uzbrojenie: u16 przed rekordem mecha to wiersz tablicy COMPDATA+0x2A430 (21 numerów broni
    po 2 B, 0 = puste). Tak liczy to gra (kod 0x148500), więc nic tu nie jest zgadywane.
  broń, 36 B od COMPDATA+0x328A0: 0 i 4 nazwy, 8 miejsce (bit 6 = strzał), 10 siła, 12 i 13 zasięg,
    14 celność, 16 krytyk, 18 amunicja, 19 EN, 20 morale, 22 rangi terenu,
    26 rodzaj (1 zwykła, 2 ALL, 4 TRI, 8 PLA, 16 łączona; 0 przy niezerowym bajcie 27 to MAP),
    32 bit 0 = P, bit 1 = wiązka, 33 (>>3) i 34 wymagana umiejętność i jej poziom
    (1 Newtype, 2 Newtype X, 3 technika refu, 4 Oversense)
    31 miejsca na części (0x36E898), 37 bariera, 38 pancerz, 39 sprzęt, 40 cechy (24 bity),
    43 rodzaj uniku i Overskill (bajty mecha, kod ekranu maszyny 0x36D700)
  rozstawienie: trzy tablice w rekordzie sceny (adresy ustawia jej kod):
    jednostki po 22 B: 0 klucz, 4 mech, 8 pilot, 10 poziom, 14 ulepszenie, 16 część
    klucze po 29 B: 0 strona, 1 nazwa, 24 szyk, 25 x, 26 y, 27 kierunek
    fale po 8 B: pierwsza jednostka i liczba jednostek
  strona klucza (kolor znacznika sprawdzony w grze): 0 gracz, 1-3 sojusznicy sterowani przez grę
    (niebieski), 4-7 strona trzecia (żółty), 8-11 (zielony), 12-15 wróg (czerwony)
  stały skład gracza: kod sceny woła 0x1b02a0 z adresem tablicy (4 B nagłówka, potem rekordy
    po 24 B: mech, 0xFFFF, para znacznika załogi, pilot, 0xFFFF, poziom…). To jednostki, które
    scena sama wpisuje (start i posiłki), nie wybór z hangaru. Para (100, 100) to drugi pilot
    przy poprzedniej maszynie. Rand odc. 1: Gunleon/Rand+Mel, Gundam X Divider/Garrod, Gachico/Gain.
  kolejność gry: nakładka w init zapisuje pod 0x594f98 strumień poleceń po 12 B. Pętla ELF
    0x140ef0 skacze JT 0x434140: typ 17 to przerywnik (id w polu +4, 0x200170 → 0x1dbf40 na
    liście *0x5952d8 z gettera nakładki +0xB0), typ 5 to bitwa na mapie. Przerywniki 17 przed
    pierwszym 5 to otwarcie (Rand odc. 1: bazar id 1, potem mapa, potem id 2).
  wstęp mapy: pierwszy jal 0x17a960 w nakładce (start_event) ze skryptem VM; op 15 to numer
    zdarzenia = grupa dymków. Rand odc. 1: mapy 0–2 aż do „解体だ！！”.
  koniec mapy: w skrypcie start_event, który ma op 31 (stan zwycięstwa, ELF 0x177b60),
    op 15 po ostatniej komendzie ≥5000 (animacja walki). Rand odc. 1: grupy 7–9
    (Crusher → Czarny Krzyż Południa). Reszta typu 1 to dialogi warunkowe.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor/retro-trans/tools')]

import banlz                                                          # noqa: E402
import compdata_index as ci                                           # noqa: E402
import pool as pool_mod                                               # noqa: E402
import srwz_build as sb                                               # noqa: E402
import srwz_disc as disc                                              # noqa: E402

MECH, PILOT = 0x4CAE4, 0x2160
ROWS, GUNS = 0x2A430, 0x328A0
SKILLS, SPIRITS = 0x2FB470, 0x2FBD10       # tablice w programie (48 B i 16 B na wpis)


def talk_index(rec: bytes) -> tuple[dict, list[int]]:
    """Polecenia dialogu w rekordzie sceny: offset napisu -> [typ, grupa].

    Typ 1 to dymek na mapie bitwy, typ 2 — przerywnik, typ 0 — hasło albo krótka
    odpowiedź. Grupa rośnie po znaczniku 0x4B (koniec zdarzenia). Wstęp bitwy to
    grupy z pierwszego start_event (0x17a960) w nakładce; koniec mapy — op 15
    po ost. komendzie ≥5000 w skrypcie z op 31 (zwycięstwo). Reszta typu 1 to
    dialogi warunkowe (dołączenie, starcie, zestrzelenie). Bez start_event:
    pierwsza grupa mapy zostaje wstępem,
    a grupy z najwyżej czterema kwestiami typu 1 — warunkowymi.
    """
    texts = {o: t.decode('cp932') for o, t, _ in sb.stage_strings(rec)}
    talks = []
    for at in range(0, len(rec) - 31, 16):
        w = struct.unpack_from('<8I', rec, at)
        if w[0] > 4 or w[5] or not w[4]:
            continue
        o = w[4] - sb.STAGE_BASE
        if 0 <= o < len(rec) and o in texts and '\n' in texts[o]:
            talks.append((at, w[0], o))
    if not talks:
        return {}, []
    ends = []
    for at in range(talks[0][0], talks[-1][0] + 64, 16):
        if at + 16 <= len(rec) and struct.unpack_from('<4I', rec, at) == (0x4B, 0, 0, 0):
            ends.append(at)
    out, grupa, te, sizes = {}, 0, 0, defaultdict(int)
    seen = set()
    for at, typ, o in talks:
        if o in seen:
            continue
        while te < len(ends) and ends[te] < at:
            grupa += 1
            te += 1
        out[o] = [typ, grupa]
        seen.add(o)
        if typ == 1:
            sizes[grupa] += 1
    intro = set(_intro_maps(rec))
    end = set(_ending_maps(rec)) - intro
    if intro:
        return out, sorted(g for g in sizes if g not in intro and g not in end)
    start = min(sizes, default=None)
    return out, sorted(g for g, n in sizes.items() if n <= 4 and g != start and g not in end)


def _simm(w):
    return (w & 0xFFFF) - ((w & 0x8000) << 1)


START_EVENT = 0x0C000000 | (0x17A960 >> 2)  # jal 0x17a960 — start skryptu zdarzenia mapy


def _vm_maps(rec: bytes, start: int) -> list[int]:
    """Numery zdarzeń mapy (op 15) ze skryptu po 16 B, aż do op 11."""
    maps = []
    for at in range(start, min(len(rec) - 15, start + 0x2000), 16):
        w = struct.unpack_from('<4I', rec, at)
        if w[0] == 15 and w[1] < 64 and w[2] == 0:
            maps.append(w[1])
        elif w[0] == 11 and w[1] == 0:
            break
    return maps


def _intro_maps(rec: bytes) -> list[int]:
    """Zdarzenia wstępu bitwy: pierwszy jal 0x17a960 w nakładce ze skryptem w rekordzie.

    Handler fazy przy turze gracza woła start_event. Rec 13: mapy 0, 1, 2
    (Geraba → „解体だ！！”). Pusty albo obcy wskaźnik — następne wywołanie.
    """
    reg = {}
    for o in range(0, min(len(rec), 0x2000) - 4, 4):
        w = struct.unpack_from('<I', rec, o)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = _simm(w)
        if op == 15:
            reg[rt] = (w & 0xFFFF) << 16
        elif op == 9 and rs in reg:
            reg[rt] = reg[rs] + imm
        elif op == 9 and rs == 0:
            reg[rt] = imm
        elif w == START_EVENT:
            a0 = reg.get(4)
            if a0 and sb.STAGE_BASE <= a0 < sb.STAGE_BASE + len(rec):
                maps = _vm_maps(rec, a0 - sb.STAGE_BASE)
                if maps:
                    return maps
    return []


def _ending_maps(rec: bytes) -> list[int]:
    """Op 15 na końcu skryptu ze zwycięstwem (op 31): po ostatniej komendzie ≥5000.

    Interpreter 0x176c80: op 31 ustawia stan bitwy na 2 (ELF 0x177b60). Rec 13
    skrypt 0x3d50 gra 4–9, a po animacji 5000+ zostaje 7, 8, 9 (Crusher →
    Czarny Krzyż). Kolejność jak w skrypcie, bez powtórzeń.
    """
    reg, out, have = {}, [], set()
    for o in range(0, min(len(rec), 0x2000) - 4, 4):
        w = struct.unpack_from('<I', rec, o)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = _simm(w)
        if op == 15:
            reg[rt] = (w & 0xFFFF) << 16
        elif op == 9 and rs in reg:
            reg[rt] = reg[rs] + imm
        elif op == 9 and rs == 0:
            reg[rt] = imm
        elif w == START_EVENT:
            a0 = reg.get(4)
            if not a0 or not (sb.STAGE_BASE <= a0 < sb.STAGE_BASE + len(rec)):
                continue
            ops, start = [], a0 - sb.STAGE_BASE
            for at in range(start, min(len(rec) - 15, start + 0x2000), 16):
                ww = struct.unpack_from('<4I', rec, at)
                ops.append(ww)
                if ww[0] == 11 and ww[1] == 0:
                    break
            if not any(x[0] == 31 for x in ops):
                continue
            last_hi = max((i for i, x in enumerate(ops) if x[0] >= 5000), default=-1)
            for x in ops[last_hi + 1:]:
                if x[0] == 15 and x[1] < 64 and x[2] == 0 and x[1] not in have:
                    have.add(x[1])
                    out.append(x[1])
    return out


def ending_groups(rec: bytes) -> list[int]:
    """Grupy dymków końca mapy, bez wstępu bitwy."""
    intro = set(_intro_maps(rec))
    return [g for g in _ending_maps(rec) if g not in intro]


def _thunk_va(rec: bytes, off: int) -> int | None:
    """lui v0 / jr ra / addiu v0 — stały adres zwracany przez getter nakładki."""
    if off + 12 > len(rec):
        return None
    w0, w1, w2 = struct.unpack_from('<3I', rec, off)
    if w0 >> 16 != 0x3C02 or w1 != 0x03E00008 or w2 >> 16 != 0x2442:
        return None
    return ((w0 & 0xFFFF) << 16) + _simm(w2)


def _flow_va(rec: bytes) -> int | None:
    """Adres strumienia poleceń, który init nakładki zapisuje pod 0x594f98."""
    reg = {}
    for o in range(0, min(len(rec), 0x2000) - 4, 4):
        w = struct.unpack_from('<I', rec, o)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = _simm(w)
        if op == 15:
            reg[rt] = (w & 0xFFFF) << 16
        elif op == 9 and rs in reg:
            reg[rt] = reg[rs] + imm
        elif op == 9 and rs == 0:
            reg[rt] = imm
        elif op == 43 and rs in reg and reg[rs] + imm == 0x594F98:
            return reg.get(rt)
    return None


def opening_groups(rec: bytes, mowa: dict) -> list[int]:
    """Grupy przerywnika grane przed bitwą: polecenie 17 przed pierwszym typem 5.

    0x1748a0 zjada rekordy 12 B (typ, a, id, ptr); 0x140ef0/JT 0x434140 woła dla 17
    0x225040 → 0x200170(id) → 0x1dbf40, a dla 5 — mapę. Getter +0xB0: słowo 0 to
    lista (ptr, id) kończąca się zerem; dymki typu 0/2 w [ptr, następny ptr) to
    kwestie tego id. Bez typu 5 nie ma podziału — otwarcie zostaje puste.
    """
    va = _flow_va(rec)
    if not va or not (sb.STAGE_BASE <= va < sb.STAGE_BASE + len(rec)):
        return []
    pre, seen_map, o = [], False, va - sb.STAGE_BASE
    for _ in range(40):
        if o + 12 > len(rec):
            break
        typ, cid = struct.unpack_from('<H', rec, o)[0], struct.unpack_from('<H', rec, o + 4)[0]
        if typ > 83:
            break
        if typ == 5:
            seen_map = True
        if typ == 17 and not seen_map:
            pre.append(cid)
        o += 12
        if typ == 3:
            break
    if not pre or seen_map is False:
        return []
    g = _thunk_va(rec, 0xB0)
    if not g or not (sb.STAGE_BASE <= g < sb.STAGE_BASE + len(rec) - 4):
        return []
    lst = struct.unpack_from('<I', rec, g - sb.STAGE_BASE)[0]
    if not (sb.STAGE_BASE <= lst < sb.STAGE_BASE + len(rec) - 8):
        return []
    cuts, o = [], lst - sb.STAGE_BASE
    for _ in range(40):
        ptr, cid = struct.unpack_from('<2I', rec, o)
        if not ptr or not (sb.STAGE_BASE <= ptr < sb.STAGE_BASE + len(rec)):
            break
        cuts.append((ptr - sb.STAGE_BASE, cid))
        o += 8
        if o + 8 > len(rec):
            break
    if not cuts:
        return []
    ranges, end = {}, o
    for i, (start, cid) in enumerate(cuts):
        ranges[cid] = (start, cuts[i + 1][0] if i + 1 < len(cuts) else end)
    out, have = [], set()
    for cid in pre:
        if cid not in ranges:
            continue
        lo, hi = ranges[cid]
        for at in range(lo, max(lo, hi - 31), 16):
            w = struct.unpack_from('<8I', rec, at)
            if w[0] not in (0, 2) or w[5] or not w[4]:
                continue
            info = mowa.get(w[4] - sb.STAGE_BASE)
            if not info or info[0] not in (0, 2) or info[1] in have:
                continue
            have.add(info[1])
            out.append(info[1])
    return out


REGISTER = 0x0C000000 | (0x1B02A0 >> 2)     # jal 0x1b02a0 — scena wpisuje stały skład gracza


def _reg_a0(d: bytes, jal: int) -> int | None:
    """Wartość a0 tuż przed jal: lui/addiu albo addiu z zera."""
    reg, a0 = {}, None
    for o in range(max(0, jal - 80), jal, 4):
        w = struct.unpack_from('<I', d, o)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = (w & 0xFFFF) - ((w & 0x8000) << 1)
        if op == 15:
            reg[rt] = (w & 0xFFFF) << 16
        elif op == 9 and rs in reg:
            reg[rt] = reg[rs] + imm
        elif op == 9 and rs == 0:
            reg[rt] = imm
        if 4 in reg:
            a0 = reg[4]
    return a0


def player_units(d: bytes) -> list:
    """Stały skład i posiłki gracza z wywołań 0x1b02a0 (nie wybór z hangaru).

    Każda paczka to lista ``[mech, pilot, poziom, [załoga…]]``. Pusta paczka odpada.
    """
    out = []
    for o in range(0, len(d) - 3, 4):
        if struct.unpack_from('<I', d, o)[0] != REGISTER:
            continue
        a0 = _reg_a0(d, o)
        if not a0:
            continue
        at = a0 - sb.STAGE_BASE
        if not (0 <= at < len(d) - 28):
            continue
        at += 4                                          # nagłówek 4 B, potem rekordy 24 B
        batch = []
        while at + 24 <= len(d):
            w = struct.unpack_from('<12H', d, at)
            if w[1] != 0xFFFF or w[5] != 0xFFFF or w[0] in (0, 0xFFFF):
                break
            if w[2] == 100 and w[3] == 100 and batch and w[4] != 0xFFFF:
                batch[-1][3].append(w[4])
            elif w[4] != 0xFFFF:
                batch.append([w[0], w[4], w[6], []])
            at += 24
        if batch:
            out.append(batch)
    return out


def deployment(d: bytes) -> list[list[dict]]:
    """Fale -> klucze -> jednostki, czytane tak jak robi to gra (kod 0x17FE20 i 0x17F260)."""
    at = sb.deploy_tables(d)
    if not at:
        return []
    count, waves, o = (at[1] - at[0]) // 22, [], at[2]
    rows = [struct.unpack_from('<11H', d, at[0] + 22 * i) for i in range(count)]
    while waves == [] or waves[-1][1]:                    # fale dzielą tablicę bez reszty, ostatnia jest pusta
        first, n = struct.unpack_from('<II', d, o)
        if first != sum(waves[-1]) if waves else first:
            raise SystemExit(f'nieznany układ fal: {first}, {n}')
        waves.append((first, n))
        o += 8
    out = []
    for first, n in waves[:-1]:
        wave = []
        for r in rows[first:first + n]:
            e = d[at[1] + 29 * r[0]:at[1] + 29 * r[0] + 29]
            if not wave or wave[-1]['nr'] != r[0]:
                if e[0] > 15:
                    raise SystemExit(f'nieznana strona klucza: {e[0]}')
                wave.append(dict(nr=r[0], strona=e[0], nazwa=e[1:24].split(b'\0')[0].decode('cp932'), szyk=e[24] & 3, jednostki=[]))
            wave[-1]['jednostki'].append([r[2], r[4], r[5], r[7], r[8]])
        out.append(wave)
    return out


def difficulty(d: bytes, waves: int) -> list[list[int]]:
    """Zestawy fal [HARD, NORMAL, EASY], z których gra wystawia jedną.

    Start: kod sceny woła 0x180030 (numer fali w a0); przy trzech wariantach sprawdza przed każdym
    wywołaniem poziom trudności (gp-0x7A48: 2 HARD, 1 NORMAL, 0 EASY). W trakcie misji: zdarzenie
    4 (trzy numery) i po nim 5 (-1); kolejność argumentów z kodu 0x177120."""
    word = lambda o: struct.unpack_from('<I', d, o)[0]
    sets, calls, last = [], [], 0
    for o in range(8, sb.deploy_tables(d)[0], 4):
        if word(o) != 0x0C000000 | 0x180030 >> 2:
            continue
        num, cond = None, False
        for p in range(o + 4, max(last, o - 64), -4):
            w = word(p)
            if num is None and w in (0x0000202D, 0x00002021, 0x00002025):          # move a0, zero
                num = 0
            elif num is None and w >> 16 == 0x2404:                                 # addiu a0, zero, n
                num = w & 0xFFFF
            cond |= w >> 26 in (32, 36) and w >> 21 & 31 == 28 and w & 0xFFFF == 0x85B8
        last = o
        if num is None or num >= waves:
            continue
        calls.append((num, cond))
    k = 0
    while k < len(calls):
        trio = calls[k:k + 3]
        if len(trio) == 3 and all(c for _, c in trio):
            sets.append([n for n, _ in trio])
            k += 3
        else:
            k += 1
    for o in range(0, len(d) - 24, 4):
        v = struct.unpack_from('<6i', d, o)
        if v[0] == 4 and v[4:] == (5, -1) and all(0 <= x < waves for x in v[1:4]):
            sets.append(list(v[1:4]))
    return [x for k, x in enumerate(sets) if x not in sets[:k]]


def abilities(comp: bytes, get) -> dict:
    """Nazwy i opisy zdolności maszyn; te same tablice, z których gra składa ekran maszyny (kod 0x36D700)."""
    text = lambda at: get(struct.unpack_from('<I', comp, at)[0]) or ''
    pick = lambda names, descs, ids: {n: [text(names + 4 * n), text(descs + 4 * n)] for n in ids}
    return dict(cechy=pick(0x4C8E0, 0x4C9B0, range(24)), bariera=pick(0x4C94C, 0x4CA20, range(1, 9)),
                pancerz=pick(0x4C970, 0x4CA70, range(1, 5)), sprzet=pick(0x4C990, 0x4CA50, range(4)),
                unik={1: [text(0x4C9A8), text(0x4CAD0)], 3: [text(0x4C940), text(0x4CA10)]},
                overskill={n: [text(0x4C944), text(0x4CA90 + 4 * n)] for n in range(1, 15)})


def refresh_talks(stage: Path, dst: Path):
    """Dopisz indeks dymków z gotowego STAGE.BIN, bez reszty ISO."""
    data = json.loads(dst.read_text(encoding='utf-8'))
    for n, rec in enumerate(sb.Archive(stage.read_bytes()).recs):
        mowa, warunek = talk_index(rec)
        s = data['sceny'].setdefault(str(n), {})
        s['mowa'] = {str(o): v for o, v in mowa.items()}
        s['warunkowe'] = warunek
        s['otwarcie'] = opening_groups(rec, mowa)
        s['zakonczenie'] = ending_groups(rec)
        s['gracz'] = player_units(rec)
    dst.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    nmap = sum(1 for s in data['sceny'].values() for t, _ in s.get('mowa', {}).values() if t == 1)
    print(dst, dst.stat().st_size, 'B; dymki na mapie', nmap)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso')
    ap.add_argument('--stage', type=Path, help='tylko odśwież indeks dymków z STAGE.BIN')
    ap.add_argument('--out', default=HERE.parent / 'data/czytanki-dane.json', type=Path)
    a = ap.parse_args()
    if a.stage:
        refresh_talks(a.stage, a.out)
        return
    if not a.iso:
        raise SystemExit('podaj --iso albo --stage')
    d = disc.Disc(a.iso)
    elf = d.check()
    comp = bytes(next(iter(banlz.decompress_all(d.read('DATA/COMPDATA.BN'))))[1])
    entries = list(pool_mod.entries(comp))
    get = ci.make_resolver(entries, {s: i for i, (s, _, _) in enumerate(entries)})
    u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
    u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]
    cstr = lambda b, o: b[o:b.index(b'\0', o)].decode('cp932', 'replace')
    estr = lambda v: cstr(elf, v - sb.VA) if 0x3F0000 < v < 0x450000 else ''

    out = {'mechy': [], 'piloci': [], 'umiejetnosci': [], 'duchy': [], 'zdolnosci': abilities(comp, get), 'encyklopedia': {}, 'sceny': {}}
    for i in range(806):
        r = comp[MECH + 68 * i:MECH + 68 * i + 68]
        guns = []
        row = struct.unpack_from('<21H', comp, ROWS + 42 * u16(comp, MECH - 4 + 68 * i))
        for n in filter(None, row):
            b = comp[GUNS + 36 * n:GUNS + 36 * n + 36]
            guns.append([b[8] & 63, get(struct.unpack_from('<I', b, 4)[0]) or '', int(bool(b[8] & 64)), u16(b, 10), b[12], b[13],
                         struct.unpack('b', b[14:15])[0], struct.unpack('b', b[16:17])[0], b[18], b[19], b[20],
                         list(b[22:26]), b[26], b[32] & 3, int(not b[26] and b[27] > 0), b[33] >> 3, b[34]])
        out['mechy'].append(dict(
            nazwa=get(u16(r, 0) | u16(r, 2) << 16) or '', hp=struct.unpack_from('<I', r, 4)[0], en=u16(r, 8),
            celownik=u16(r, 10), zwrotnosc=u16(r, 12), pancerz=u16(r, 14), ruch=r[16], rozmiar=r[17], typ=r[32],
            rangi=list(r[33:37]), pilot=u16(r, 46), seria=r[57], wpis=u16(r, 58), bron=guns,
            czesci=r[31], zdolnosci=dict(cechy=[k for k in range(24) if u32(r, 40) >> k & 1], bariera=r[37], pancerz=r[38],
                                         sprzet=[k for k in range(4) if r[39] >> k & 1], unik=r[43] & 7, overskill=r[43] >> 3 & 15)))
    for i in range(933):
        r = comp[PILOT + 176 * i:PILOT + 176 * i + 176]
        out['piloci'].append(dict(
            alias=r[2:23].split(b'\0')[0].decode('cp932', 'replace'), sp=r[74],
            staty=[r[75], r[76], r[77], r[78], r[79], r[80]], rangi=list(r[82:86]), seria=r[95], wpis=u16(r, 96),
            duchy=[list(r[100 + 3 * k:103 + 3 * k]) for k in range(5) if r[100 + 3 * k] not in (0, 255)],
            umiejetnosci=[[r[115 + 10 * k] & 127, [x for x in r[116 + 10 * k:125 + 10 * k] if x != 255]]
                          for k in range(6) if r[115 + 10 * k] & 127]))
    at = SKILLS
    while at < SPIRITS:
        out['umiejetnosci'].append([estr(struct.unpack_from('<I', elf, at)[0]), estr(struct.unpack_from('<I', elf, at + 44)[0])])
        at += 48
    for k in range(40):
        v = struct.unpack_from('<3I', elf, SPIRITS + 16 * k)
        out['duchy'].append([estr(v[0]), estr(v[2])])
    for kind, name in (('postacie', 'PT'), ('maszyny', 'RT'), ('hasla', 'KW')):
        rows = []
        for rec in sb.Archive(d.read(f'DATA/MTVZKN{name}.BIN')).recs:
            c = {k: v.rstrip(b'\0').decode('cp932', 'replace') for k, v in sb.zkn_chunks(rec)[0]}
            rows.append({k: c[k] for k in ('CHFN', 'CHNN', 'RBTN', 'WORD', 'PRDC', 'SRCE', 'DSCR', 'DSC2', 'HEIT', 'WEIT', 'PLTN') if c.get(k)})
        out['encyklopedia'][kind] = rows
    ids = sb.speaker_ids(comp, sb.Archive(d.read('DATA/MTVZKNPT.BIN')).recs)
    for n, rec in enumerate(sb.Archive(d.read('DATA/STAGE.BIN')).recs):
        texts = sb.stage_strings(rec)
        ptr = sb.stage_pointers(rec, texts)
        who, caps = {}, []
        for off, raw, _ in texts:
            t = raw.decode('cp932')
            if re.fullmatch(r'[ 　]*\n[　]*～[^\n]*～', t):
                caps.append([off, t.strip()])
            elif '\n' in t:
                own = {ids.get(struct.unpack_from('<I', rec, p - 4)[0]) for p in ptr[off] if p >= 4} - {None}
                if len(own) == 1:
                    who[off] = [t.split('\n')[0], own.pop()]
        waves = deployment(rec)
        mowa, warunek = talk_index(rec)
        out['sceny'][n] = dict(podpisy=caps, mowcy=who, fale=waves, trudnosc=difficulty(rec, len(waves)) if waves else [],
                               mowa={str(o): v for o, v in mowa.items()}, warunkowe=warunek,
                               otwarcie=opening_groups(rec, mowa), zakonczenie=ending_groups(rec),
                               gracz=player_units(rec))
    owners = defaultdict(set)                 # zostają tylko imiona, które nosi więcej niż jedna osoba
    for s in out['sceny'].values():
        for alias, full in s['mowcy'].values():
            owners[alias].add(full)
    for s in out['sceny'].values():
        s['mowcy'] = {k: full for k, (alias, full) in s['mowcy'].items() if len(owners[alias]) > 1}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(a.out, a.out.stat().st_size, 'B; mechy', len(out['mechy']), 'piloci', len(out['piloci']),
          'jednostki w scenach', sum(len(q['jednostki']) for s in out['sceny'].values() for f in s['fale'] for q in f))


if __name__ == '__main__':
    main()
