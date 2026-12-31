#!/usr/bin/env python3
"""Odczyt danych do Czytanek SRW Z z oryginalnego ISO (tylko do odczytu).

    python tools/czytanki_dane.py --iso "SRWZ.iso"        # -> data/czytanki-dane.json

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
  jednostka w scenie, 22 B: 0 i 2 numery klucza, 4 mech, 8 pilot, 10 i 12 poziom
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


def units(d: bytes) -> list[list[tuple]]:
    """Tabele jednostek: wpisy co 22 B, rozpoznane po zakresach pól i sąsiedztwie."""
    ok = {}
    for o in range(len(d) - 22):
        v = struct.unpack_from('<11H', d, o)
        if (v[0] < 130 and v[1] < 130 and 0 < v[2] < 806 and 0 < v[4] < 933 and 0 < v[5] == v[6] < 100
                and v[7] <= 60 and v[8] < 400 and v[9] <= 4 and v[10] in (0, 1, 2, 128, 129, 130)
                and (v[3] == 0xFDFD or v[3] < 933)):
            ok[o] = v
    keep = {o for o in ok if o + 22 in ok or o - 22 in ok or ok[o][3] == 0xFDFD}
    chains, seen = [], set()
    for o in sorted(keep):
        if o not in seen:
            t = [o]
            while t[-1] + 22 in keep:
                t.append(t[-1] + 22)
            seen |= set(t)
            chains.append(t)
    used, out = set(), []
    for t in sorted(chains, key=lambda t: -(len(t) + 5 * (ok[t[0]][3] == 0xFDFD))):
        if t[0] not in used and t[-1] + 21 not in used:
            used |= set(range(t[0], t[-1] + 22))
            out.append(t)
    return [[ok[o] for o in t] for t in sorted(out)]


def squads(d: bytes) -> dict[int, str]:
    """Nazwy kluczy: wpisy po 29 B (znacznik, nazwa 24 B, pozycja, kierunek)."""
    runs, pos = [], -99
    for m in re.finditer(rb'(?=([\x01-\x1f])((?:[\x81-\x9f\xe0-\xef][\x40-\xfc]){2,11})\0)', d):
        at, name = m.start() + 1, m[2].decode('cp932', 'replace')
        if d[at + len(m[2]):at + 24].strip(b'\0') or m[1] == b'\n' or not re.fullmatch(r'[ァ-ヶー・一-鿿０-９Ａ-Ｚぁ-ん]+', name):
            continue
        if at - pos != 29:
            runs.append([])
        runs[-1].append(name)
        pos = at
    return dict(enumerate(max(runs, key=len))) if runs else {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', required=True)
    ap.add_argument('--out', default=HERE.parent / 'data/czytanki-dane.json', type=Path)
    a = ap.parse_args()
    d = disc.Disc(a.iso)
    elf = d.check()
    comp = bytes(next(iter(banlz.decompress_all(d.read('DATA/COMPDATA.BN'))))[1])
    entries = list(pool_mod.entries(comp))
    get = ci.make_resolver(entries, {s: i for i, (s, _, _) in enumerate(entries)})
    u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
    cstr = lambda b, o: b[o:b.index(b'\0', o)].decode('cp932', 'replace')
    estr = lambda v: cstr(elf, v - sb.VA) if 0x3F0000 < v < 0x450000 else ''

    out = {'mechy': [], 'piloci': [], 'umiejetnosci': [], 'duchy': [], 'encyklopedia': {}, 'sceny': {}}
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
            rangi=list(r[33:37]), pilot=u16(r, 46), seria=r[57], wpis=u16(r, 58), bron=guns))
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
            rows.append({k: c[k] for k in ('CHFN', 'CHNN', 'RBTN', 'WORD', 'PRDC', 'SRCE', 'DSCR') if c.get(k)})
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
        tab = [[[v[1], v[2], v[4], v[5]] for v in t] for t in units(rec)]
        out['sceny'][n] = dict(podpisy=caps, mowcy=who, klucze=squads(rec), jednostki=tab)
    owners = defaultdict(set)                 # zostają tylko imiona, które nosi więcej niż jedna osoba
    for s in out['sceny'].values():
        for alias, full in s['mowcy'].values():
            owners[alias].add(full)
    for s in out['sceny'].values():
        s['mowcy'] = {k: full for k, (alias, full) in s['mowcy'].items() if len(owners[alias]) > 1}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(a.out, a.out.stat().st_size, 'B; mechy', len(out['mechy']), 'piloci', len(out['piloci']),
          'jednostki w scenach', sum(len(t) for s in out['sceny'].values() for t in s['jednostki']))


if __name__ == '__main__':
    main()
