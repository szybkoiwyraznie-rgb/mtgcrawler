#!/usr/bin/env python3
"""Buduje polskie ISO Super Robot Wars Z z oryginalnego SLPS-25887.

    python srwz_build.py --iso "gra.iso" --out output/SRWZ_PL.iso

Każda powierzchnia: odczyt oryginału -> podmiana japońskich napisów na polskie
ze słownika -> odbudowa w formacie gry -> odczyt zwrotny. Brakujący przekład
zostaje po japońsku i trafia do raportu. Błąd struktury przerywa budowę.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor' / 'retro-trans' / 'tools')]

import banlz                                                          # noqa: E402
import compdata_pool                                                  # noqa: E402
import srwz_disc as disc                                              # noqa: E402
import srwz_font as font                                              # noqa: E402
import zkn                                                            # noqa: E402
from srwz_font import EncodeError, encode_dialog, encode_menu, encode_pros, encode_quote, pros_width, width  # noqa: E402
from srwz_views import Views, brackets, newest, norm                          # noqa: E402

VERSION = '1.7'
JP = re.compile(r'[぀-ヿ一-鿿]')
PRINTF = re.compile(rb'%[-0-9.l]*[a-zA-Z]')
STAGE_BASE = 0x7566F0        # rekord sceny w RAM (nakładka 0x756700 minus 16 B nagłówka)
STAGE_LIMIT = 211328         # dalej zaczyna się kod czcionki (0x78A070)
COMP_BASE = 0x6D6800
COMP_SIZE = 0x7FF00          # za COMPDATA w RAM leży scena
BOX, BOX_LINES = 34, 3
BOX_MAP = 32                 # okno dialogu na mapie bitwy jest węższe i obcina prawy brzeg
EXPAND = {'$F': 14, '$n': 7, '$f': 7, '$l': 6, '$c': 14}


class BuildError(SystemExit):
    pass


# --------------------------------------------------------------- łamanie tekstu
def cols(text):
    for k, v in EXPAND.items():
        text = text.replace(k, 'x' * v)
    return width(re.sub(r'<-?\d+>', 'xx', text))


def wrap(text, limit, first=0, last=0):
    """Zawijanie po słowach; ``first``/``last`` to miejsce na nawiasy."""
    out, cur = [], ''
    for w in text.split():
        t = f'{cur} {w}' if cur else w
        if cur and cols(t) > limit - (0 if out else first):
            out.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    if out and last and cols(out[-1]) > limit - last - (first if len(out) == 1 else 0) and ' ' in out[-1]:
        a, b = out[-1].rsplit(' ', 1)
        out[-1:] = [a, b]
    return out


def fit(jp, pl, rep, where):
    """Napis menu: zachowaj podział tłumacza, chyba że wychodzi poza szerokość oryginału."""
    rows = pl.split('\n')
    limit = max(cols(r) for r in jp.split('\n'))
    if '\n' in jp and max(map(cols, rows)) > max(limit, 24):
        again = wrap(pl.replace('\n', ' '), max(limit, 24))
        if len(again) <= max(len(jp.split('\n')), len(rows)):
            return '\n'.join(again)
    return pl


# ---------------------------------------------------------------- archiwa BanLZ
class Archive:
    def __init__(self, blob):
        self.blob = blob
        items = list(banlz.decompress_all(blob))
        self.old = [h for h, _ in items] + [len(blob)]
        self.recs = [bytes(d) for _, d in items]
        self.new = {}

    def build(self, name):
        """-> (dane, [(stara tablica, nowa)]). Nietknięte rekordy zostają bajt w bajt.

        Gra ma dwie tablice na archiwum: pozycje rekordów i rozmiary po
        rozpakowaniu. Z obu sama wylicza bufory, więc po ich poprawieniu
        rekord może urosnąć.
        """
        out, pos = bytearray(), []
        for i, raw in enumerate(self.recs):
            pos.append(len(out))
            if i in self.new and self.new[i] != raw:
                flags = banlz.parse_header(bytearray(self.blob), self.old[i])[1]
                c = banlz.compress_record(self.new[i], flags=flags)
                out += c
            else:
                out += self.blob[self.old[i]:self.old[i + 1]]
            out += b'\0' * (-len(out) % 16)
        chk = Archive(bytes(out)) if self.new else self
        if self.new and (chk.recs != [self.new.get(i, r) for i, r in enumerate(self.recs)] or chk.old[:-1] != pos):
            raise BuildError(f'{name}: odczyt zwrotny po kompresji nie zgadza się')
        return bytes(out), [(self.old, pos + [len(out)]), (list(map(len, self.recs)), list(map(len, chk.recs)))]


# ------------------------------------------------------------------------ sceny
def stage_strings(rec):
    """[(offset, bajty, miejsce do następnego napisu)] dla napisów z japońskim tekstem."""
    out, i = [], 0
    while i < len(rec):
        j = rec.find(b'\0', i)
        j = len(rec) if j < 0 else j
        if j - i > 1:
            try:
                s = rec[i:j].decode('cp932')
                if JP.search(s) and s.encode('cp932') == rec[i:j] and not any(ord(c) < 32 and c != '\n' for c in s):
                    k = j
                    while k < len(rec) and rec[k] == 0:
                        k += 1
                    out.append((i, rec[i:j], k - i))
            except UnicodeError:
                pass
        i = j + 1
    # Zera za napisem należą do niego tylko do wyrównania; dalej mogą być zerowe dane gry.
    known = {o for o, _, _ in out}
    return [(o, t, s if o + s in known else min(s, (len(t) + 8) & ~7)) for o, t, s in out]


def stage_pointers(rec, strings):
    """offset -> miejsca wskaźników; bajty samych tekstów nie są wskaźnikami."""
    ptr, inside = defaultdict(list), bytearray(len(rec) + 4)
    for o, t, _ in strings:
        if len(t) >= 8:                       # krótsze bywają samymi wskaźnikami (A0 4E 76 00 = „ｎv”)
            inside[o:o + len(t) + 1] = b'\1' * (len(t) + 1)
    for i, v in enumerate(struct.unpack_from('<%dI' % (len(rec) // 4), rec)):
        if 0 < v - STAGE_BASE < len(rec) and not any(inside[4 * i:4 * i + 4]):
            ptr[v - STAGE_BASE].append(4 * i)
    return ptr


def speaker_ids(comp, pt):
    """numer mówcy z polecenia dialogu -> pełne japońskie nazwisko (COMPDATA -> encyklopedia)."""
    full = [norm(dict(zkn_chunks(r)[0]).get('CHFN', b'').rstrip(b'\0').decode('cp932')) for r in pt]
    out = {}
    for i in range(933):
        k = struct.unpack_from('<H', comp, 0x2160 + 176 * i + 96)[0]
        if k < len(full):
            out[i] = full[k]
    return out


def box(jp_body, pl):
    """Treść dymka 3x34 albo None, gdy się nie mieści."""
    rows = [r for r in jp_body.split('\n') if r.strip()]
    if len(rows) > 1 and all(r.strip().startswith('「') and r.strip().endswith('」') for r in rows):
        menu = re.findall(r'「[^」\n]*」', pl)     # menu wyboru: każda opcja to osobny wiersz
        return menu if len(menu) == len(rows) and max(map(cols, menu)) <= BOX else None
    a = b = ''
    for x, y in ('「」', '（）'):
        if jp_body.startswith(x) and jp_body.rstrip().endswith(y):
            a, b = x, y
    pl = pl.strip()
    pl = pl[len(a):] if a and pl.startswith(a) else pl
    pl = pl[:-len(b)] if b and pl.endswith(b) else pl
    for limit in (BOX_MAP, BOX):
        out = wrap(pl, limit, 2 if a else 0, 2 if b else 0)
        if out and len(out) <= BOX_LINES:
            break
    if not out or len(out) > BOX_LINES or max(map(cols, out)) > BOX:
        return None
    out[0] = a + out[0]
    out[-1] += b
    out = [r.replace(' ', font.THIN) if cols(r) > BOX_MAP else r for r in out]
    return out if max(map(cols, out)) <= BOX else None


def place(jp, pl):
    """Podpis miejsca „～…～” wyśrodkowany spacjami tak jak w oryginale."""
    m = re.fullmatch(r'([ \u3000]*\n)([\u3000]*)(～[^\n]*～)', jp)
    if m:
        return m[1].replace('\u3000', ' ') + ' ' * max(0, round(
            (cols(m[2]) + cols(m[3].replace('～', '一')) / 2) * 11 / 13 - cols(pl) / 2)) + pl      # odstęp ma 13 px, znak JP 22 px


DEPLOY = (0x595258, 0x595260, 0x595268)    # tu kod sceny wpisuje adresy tablic jednostek, kluczy i fal


def deploy_tables(d: bytes) -> list[int] | None:
    """Położenie trzech tablic rozstawienia: jednostki, klucze, fale.

    Kod sceny wpisuje ich adresy (lui/addiu/sw) do 0x595258, 0x595260 i 0x595268."""
    reg, got = {}, {}
    for o in range(0, len(d) - 3, 4):
        w = struct.unpack_from('<I', d, o)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = (w & 0xFFFF) - ((w & 0x8000) << 1)
        if op == 15:
            reg[rt] = (w & 0xFFFF) << 16
        elif op == 9 and rs in reg:
            reg[rt] = reg[rs] + imm
        elif op == 43 and rs in reg and reg[rs] + imm in DEPLOY and rt in reg:
            got.setdefault(reg[rs] + imm, reg[rt] - STAGE_BASE)
    at = [got.get(a) for a in DEPLOY]
    return at if None not in at and 0 < at[0] < at[1] < at[2] < len(d) else None


def build_stage(blob, plan, views, ids, rep):
    arc, by = Archive(blob), defaultdict(dict)
    for r in plan:
        by[r['rec']][r['off']] = r
    stat, big = Counter(), []
    for rec, raw in enumerate(arc.recs):          # także sceny bez dialogów w planie: podpisy, cele, oddziały
        rows = by.get(rec, {})
        at = deploy_tables(raw)
        teams = range(at[1], at[1] + 29 * (max(struct.unpack_from('<H', raw, o)[0]
                                               for o in range(at[0], at[1] - 21, 22)) + 1)) if at else range(0)
        strings = [t for t in stage_strings(raw) if t[0] not in teams]
        ptr = stage_pointers(raw, strings)
        known = {o for o, _, _ in strings}
        for off in set(rows) - known:
            raise BuildError(f'STAGE rekord {rec}: plan wskazuje na brak napisu pod {off:#x}')
        todo = []
        for off, old, slot in strings:
            text = old.decode('cp932')
            row = rows.get(off)
            who, _, body = text.partition('\n')
            if row and body:
                own = [ids.get(struct.unpack_from('<I', raw, p - 4)[0]) for p in ptr[off] if p >= 4]
                name = speaker(who, own, views, rep, rec, off)
                lines = box(body, row['pl'])
                if lines is None:
                    rep['sceny_nie_miesci'].append(dict(rec=rec, off=off, plik=row['file'], element=row['element'], pl=row['pl']))
                    stat['za długie'] += 1
                    lines = wrap(row['pl'], BOX)[:BOX_LINES]
                new = encode_dialog(name + '\n' + '\n'.join(lines))
                stat['kwestie'] += 1
            else:
                pl = row['pl'] if row else views.find(text) if len(old) >= 6 or ptr[off] and off % 4 == 0 else None
                if not pl:
                    rep['sceny_bez_przekladu'][text] += 1
                    continue
                if '\n' in text and cols(text.split('\n')[0]) >= 30:      # opis hasła
                    pl = '\n'.join(wrap(pl, max(cols(t) for t in text.split('\n'))))
                new = encode_menu(place(text, pl) or brackets(text, pl))
                stat['inne napisy'] += 1
            if new != old:
                todo.append((off, old, slot, new))
        # Napisy ze wskaźnikami oddają swoje miejsce do wspólnej puli i są w niej układane od nowa.
        out, free, move = bytearray(raw), [], []
        for off, old, slot, new in sorted(todo):
            if ptr[off]:
                out[off:off + slot] = bytes(slot)
                if free and sum(free[-1]) == off:
                    free[-1][1] += slot
                else:
                    free.append([off, slot])
                move.append((off, new))
            elif len(new) < slot:
                out[off:off + slot] = new.ljust(slot, b'\0')
            elif 0 < len(short := encode_menu(views.short.get(norm(old.decode('cp932')), ''))) < slot:
                out[off:off + slot] = short.ljust(slot, b'\0')
            else:
                rep['sceny_bez_wskaznika'].append(dict(rec=rec, off=off, jp=old.decode('cp932'), brak=len(new) + 1 - slot))
        for off, new in sorted(move, key=lambda m: -len(m[1])):
            size = (len(new) + 4) & ~3
            hole = next((f for f in free if f[1] >= size), None)
            if hole:
                at = hole[0]
                hole[0], hole[1] = at + size, hole[1] - size
            else:
                out += b'\0' * (-len(out) % 4)
                at = len(out)
                out += bytes(size)
            out[at:at + len(new)] = new
            for p in ptr[off]:
                struct.pack_into('<I', out, p, STAGE_BASE + at)
        # nazwy oddziałów: pole 23 B we wpisie klucza (29 B); bajt za nim to już szyk
        for o in teams[1::29]:
            old = raw[o:o + 23].split(b'\0')[0]
            name = old.decode('cp932', 'replace')
            if not old or raw[o - 1] > 15 or raw[o + len(old):o + 23].strip(b'\0') or not JP.search(name) and not re.search('[Ａ-Ｚ]', name):
                continue
            pl = views.find(name) or next(iter(views.names.get(norm(name), {}).values()), None)
            new = encode_menu(pl) if pl else b''
            if len(new) > 22 and norm(name) in views.short:
                new = encode_menu(views.short[norm(name)])
            if out[o:o + 23] != raw[o:o + 23]:
                raise BuildError(f'STAGE rekord {rec}: nazwa oddziału pod {o:#x} nachodzi na inny napis')
            if new and len(new) < 23:
                out[o:o + 23] = new.ljust(23, b'\0')
                stat['oddziały'] += 1
            else:
                rep['oddzialy_bez_przekladu'][name] += 1
        out += b'\0' * (-len(out) % 16)
        if len(out) > STAGE_LIMIT:
            raise BuildError(f'STAGE rekord {rec}: {len(out)} B nie mieści się w pamięci gry ({STAGE_LIMIT} B)')
        big.append((len(out), rec))
        arc.new[rec] = bytes(out)
        # odczyt zwrotny po wskaźnikach: każdy, który trafiał w początek napisu, nadal trafia
        want = {o: n for o, _, _, n in todo}
        for off, places in ptr.items():
            old = raw[off:raw.index(0, off)]
            if off in want or off in known and len(old) >= 8:      # krótsze to zwykle same wskaźniki
                for p in places:
                    at = struct.unpack_from('<I', out, p)[0] - STAGE_BASE
                    got = bytes(out[at:out.index(0, at)])
                    if got != want.get(off, old):
                        raise BuildError(f'STAGE rekord {rec}: wskaźnik {p:#x} trafia w zły napis')
    rep['liczby']['STAGE'] = dict(stat, najwiekszy_rekord=max(big)[0])
    return arc


def speaker(who, own, views, rep, rec, off):
    if who in ('$n', '？？？', '') or not JP.search(who) and who.startswith('$'):
        return who
    pls = views.names.get(norm(who)) or {}
    if len(set(pls.values())) == 1:
        return next(iter(pls.values()))
    hit = {pls[o] for o in own if o in pls}
    if len(hit) == 1:
        return hit.pop()
    rep['mowcy_nierozstrzygnieci'][who if not pls else f'{who}: ' + '/'.join(sorted(set(pls.values())))] += 1
    return next(iter(pls.values())) if pls else who


# --------------------------------------------------------------------- COMPDATA
PILOTS = 0x2160, 933


def build_compdata(blob, views, ids, rep):
    rec = bytes(next(iter(banlz.decompress_all(blob)))[1])
    new, stat = {}, Counter()
    for off, raw, _ in compdata_pool.pool_mod.entries(rec):
        try:
            text = raw.decode('cp932')
        except UnicodeDecodeError:
            continue
        if not JP.search(text) and not re.search(r'[！-～]', text):
            continue
        pl = views.find(text)
        if not pl:
            if JP.search(text):
                rep['compdata_bez_przekladu'][text] += 1
            continue
        new[off] = encode_menu(brackets(text, fit(text, pl, rep, 'COMPDATA')))
        stat['napisy'] += 1
    out, plan = compdata_pool.repack(rec, new)
    out = bytearray(out)
    for i in range(PILOTS[1]):                # 933 pilotów: imię, nazwisko i nazwa skrócona w polach stałej długości
        at = PILOTS[0] + 176 * i
        get = lambda k: rec[at + k:at + k + 23].split(b'\0')[0].decode('cp932', 'replace')
        full, given = ids.get(i, ''), get(2)
        for k, size in ((2, 21), (23, 23), (46, 21)):
            jp = get(k)
            if not JP.search(jp) or jp.startswith('予備'):
                continue
            pls = views.names.get(norm(jp), {})
            pl = pls.get(full) or (next(iter(pls.values())) if len(set(pls.values())) == 1 else None)
            if k == 23:                       # nazwisko: to, co zostaje z pełnej nazwy bez imienia
                whole = next(iter(views.names.get(full, {}).values()), '')
                name = views.names.get(norm(given), {})
                name = name.get(full) or next(iter(name.values()), '')
                if name and whole.startswith(name + ' '):
                    pl = whole[len(name) + 1:]
                elif name and whole.endswith(' ' + name):
                    pl = whole[:-len(name) - 1]
            a = re.split('[・　]', ids.get(i, ''))
            b = next(iter(views.names.get(full, {}).values()), '').split(' ')
            if len(a) == len(b) > 1 and jp in a:
                pl = b[a.index(jp)]
            pl = pl or views.find(jp)
            enc = encode_menu(pl) if pl else b''
            if not 0 < len(enc) < size:
                enc = encode_menu(views.short.get(norm(jp), ''))
            if 0 < len(enc) < size:
                out[at + k:at + k + size] = enc.ljust(size, b'\0')
                stat['pola pilotów'] += 1
            else:
                rep['piloci_bez_przekladu'][jp if not pl else f'{jp}={pl} (za długie)'] += 1
    out = bytes(out)
    if len(out) > max(len(rec), COMP_SIZE):
        raise BuildError(f'COMPDATA: teksty nie mieszczą się w pamięci gry (o {plan["end"] - compdata_pool.POOL_HI} B za dużo)')
    rep['liczby']['COMPDATA'] = dict(stat, wolne_bajty=plan['free'])
    return out, (plan['end'], compdata_pool.POOL_HI)


def pack_compdata(rec, extra):
    rec = bytearray(rec)
    for at, enc in extra.items():
        rec[at:at + len(enc)] = enc
    packed = banlz.compress_record(bytes(rec))
    if bytes(next(iter(banlz.decompress_all(packed)))[1]) != rec:
        raise BuildError('COMPDATA: odczyt zwrotny nie zgadza się')
    return packed


# -------------------------------------------------------------- kwestie bitewne
def srvc_layout(b):
    """(początek indeksu, liczba wpisów, początek puli). Zmierzone na wszystkich 353 blokach."""
    mark, lo, hi, n, m = struct.unpack_from('<HBBHH', b)
    if mark != 0x4F00 or not m:
        return None
    idx = 8 + 78 * 4 + n * 8 + lo * 8 + (hi + 1) * 4
    return idx, m, idx + 8 * m


def build_srvc(blob, seg, views, rep):
    cut = struct.unpack('<%dI' % (len(seg) // 4), seg)
    out, new_cut, stat = bytearray(), [], Counter()
    for k in range(len(cut) - 1):
        b = blob[cut[k]:cut[k + 1]]
        new_cut.append(len(out))
        lay = srvc_layout(b)
        if not lay:
            out += b
            continue
        idx, m, pool = lay
        head, body, where = bytearray(b[:pool]), bytearray(), {}
        for i in range(m):
            o = struct.unpack_from('<I', b, idx + 8 * i + 4)[0]
            if o not in where:
                raw = b[pool + o:b.index(b'\0', pool + o)]
                text = raw.decode('cp932')
                pl = views.quote(text, k) or views.get(text.replace('\\n', '\n'))
                if pl:
                    rows = [r.strip() for r in re.split(r'\\n|\n', pl)]
                    if max(map(cols, rows)) > 42:
                        rows = wrap(' '.join(rows), 42)
                    if len(rows) > 3 or max(map(cols, rows)) > 42:
                        rep['cytaty_za_dlugie'].append(dict(blok=k, pl=pl))
                    raw = encode_quote('\n'.join(rows))
                    stat['kwestie'] += 1
                elif JP.search(text):
                    rep['cytaty_bez_przekladu'][text] += 1
                    rep['cytaty_bloki'].setdefault(text, [])
                    if k not in rep['cytaty_bloki'][text]:
                        rep['cytaty_bloki'][text].append(k)
                where[o] = len(body)
                body += raw + b'\0'
            struct.pack_into('<I', head, idx + 8 * i + 4, where[o])
        nb = bytes(head + body)
        nb += b'\0' * (-len(nb) % 16)
        if len(nb) > 60400:
            raise BuildError(f'SRVC blok {k}: {len(nb)} B, większy niż największy w grze')
        out += nb
    new_cut.append(len(out))
    rep['liczby']['SRVC'] = dict(stat)
    return bytes(out), struct.pack('<%dI' % len(new_cut), *new_cut)


# ------------------------------------------------------------------ encyklopedia
def zkn_chunks(rec):
    size = struct.unpack_from('<I', rec, 12)[0]
    p = zkn.deobf(rec[32:32 + size])
    out, i = [], 32
    while i + 8 <= len(p) and p[i]:
        n = struct.unpack_from('<I', p, i + 4)[0]
        out.append((p[i:i + 4].decode('latin1'), p[i + 8:i + 8 + n]))
        i += 8 + n
    return out, p[:16]


def zkn_pack(rec, head, chunks):
    body = b''.join(t.encode('latin1') + struct.pack('<I', len(d)) + d for t, d in chunks)
    end = 32 + len(body)
    p = head + b'DSIZ' + struct.pack('<I', end - 24) + b'DATA' + struct.pack('<I', end - 32) + body
    p += b'\0' * (-len(p) % 16)
    return rec[:12] + struct.pack('<2I', len(p), len(p)) + rec[20:32] + zkn.obf(p)


def build_zkn(blob, views, rep, name):
    arc, stat, top = Archive(blob), Counter(), 0
    bios = views.bios()
    for i, rec in enumerate(arc.recs):
        chunks, head = zkn_chunks(rec)
        full = norm(dict(chunks).get('CHFN', b'').rstrip(b'\0').decode('cp932'))
        out = []
        for tag, d in chunks:
            if tag in ('LOOK', 'VOIC', 'LorR'):
                out.append((tag, d))
                continue
            text = d.rstrip(b'\0').decode('cp932')
            pl = None
            if tag in ('DSCR', 'DSC2'):
                pl = bios.get(norm(text))
                if pl:
                    # wiersz japoński ma stałą szerokość, polski łamiemy do tej samej
                    w = {'KW': 48, 'RT': 52, 'PT': 32}[name]
                    pl = '\n'.join('\n'.join(wrap(par, w)) for par in pl.split('\n'))
            elif tag in ('CHFN', 'CHNN', 'PLTN'):
                names = views.names.get(norm(text)) or {}
                pl = names.get(full) or (next(iter(names.values())) if len(set(names.values())) == 1 else None) or views.get(text)
            elif tag in ('HEIT', 'WEIT'):
                pl = measure(text)
            else:
                pl = views.get(text) or views.get(text.strip('「」'))
            if pl:
                out.append((tag, encode_menu(pl)))
                stat[tag] += 1
            else:
                if JP.search(text):
                    rep['encyklopedia_bez_przekladu'][f'{tag}: {text}'] += 1
                out.append((tag, d))
        new = zkn_pack(rec, head, out)
        if zkn_chunks(new)[0] != out:
            raise BuildError(f'Encyklopedia {name}, wpis {i}: odczyt zwrotny nie zgadza się')
        arc.new[i] = new
    rep['liczby']['MTVZKN' + name] = dict(stat)
    return arc


def measure(text):
    t = text.translate({**{0xFF10 + i: str(i) for i in range(10)}, 0xFF0E: ',', 0xFF0C: ' ', 0xFF4D: ' m',
                        0xFF54: ' t', 0xFF4B: ' k', 0xFF47: 'g', 0xFF0D: '-'})
    return None if JP.search(t) else t.replace(' k g', ' kg').replace(' k m', ' km')


# -------------------------------------------------------------------- pozostałe
def build_hsfc(blob, views, rep):
    """Streszczenia odcinków: stała tablica, 3 wiersze po 50 B na odcinek."""
    arc = Archive(blob)
    rec, n = bytearray(arc.recs[0]), 0
    for at in range(32, len(rec) - 149, 150):
        rows = [rec[at + 50 * i:at + 50 * i + 50].split(b'\0')[0].decode('cp932') for i in range(3)]
        if not any(map(JP.search, rows)):
            continue
        pl = [views.get(r) for r in rows if r.strip('\u3000 ')]
        if None in pl:
            rep['streszczenia_bez_przekladu'].update(r for r, p in zip([r for r in rows if r.strip('\u3000 ')], pl) if p is None)
            continue
        lines = [' '.join(p.split()) for p in pl]
        if max(map(len, map(encode_menu, lines))) > 49 or max(map(cols, lines)) > 48:
            lines = wrap(' '.join(lines), 48)
        enc = [encode_menu(t) for t in lines]
        if len(enc) > 3 or max(map(len, enc)) > 49:      # polskie litery mają 2 B: węższe łamanie
            for w in range(47, 38, -1):
                enc = [encode_menu(t) for t in wrap(' '.join(lines), w)]
                if len(enc) <= 3 and max(map(len, enc)) <= 49:
                    break
            else:
                rep['streszczenia_za_dlugie'].append(' '.join(lines))
                continue
        rec[at:at + 150] = b''.join(e.ljust(50, b'\0') for e in enc + [b''] * (3 - len(enc)))
        n += 1
    arc.new[0] = bytes(rec)
    rep['liczby']['HSFC'] = {'streszczenia': n}
    return arc


def build_mapname(blob, views, rep):
    out, n = bytearray(blob), 0
    for at in range(0, len(blob), 256):
        text = blob[at:at + 256].split(b'\0')[0].decode('cp932')
        pl = views.get(text)
        if pl:
            out[at:at + 256] = encode_menu(pl).ljust(256, b'\0')
            n += 1
        elif JP.search(text):
            rep['mapy_bez_przekladu'][text] += 1
    rep['liczby']['MAPNAME'] = {'nazwy': n}
    return bytes(out)


IDSP = '\u3000'


def _pros_slots(jp_fields):
    """Miejsca linii JP w kolejności pól: (pole, budżet kolumn, wcięcie, pusta linia).

    Budżet pola to szerokość jego najszerszej linii JP — szersza linia PL miękko
    zawija się w widoku gry (patrz ``_pros_reflow``)."""
    slots = []
    for fi, jt in enumerate(jp_fields):
        lines = jt.split('\n')
        cap = max(cols(x) for x in lines)
        for ln in lines:
            slots.append((fi, cap, ln.startswith(IDSP), ln.strip(IDSP).strip() == ''))
    return slots


def _pros_reflow(pl, slots):
    """Przełam polski tekst dokładnie na linie JP; None, gdy się nie mieści.

    Widok prologu paginuje po znakach nowej linii: czeka na liczbę linii
    oryginału, a linia szersza niż najszersza linia JP pola miękko się zawija,
    dodając linię wyświetlenia. Oba odstępstwa rozsynchronizowują scroll —
    tekst jedzie skokami zamiast płynnie, a nowe zdania pojawiają się w połowie
    ekranu zamiast od dołu (upstream retro-trans/SRW-Z zweryfikował to na
    płycie, łącznie z zawieszeniem gry przy złej liczbie linii). Dlatego:
    dokładnie tyle linii co JP, każda w budżecie swojego pola, puste linie
    i wcięcia U+3000 w pozycjach JP, łamanie o minimalnej szorstkości (DP).
    Szerokości liczy ``pros_width`` (model upstream zgodny z ``encode_pros``);
    samo dopełnienie pola spacjami do rozmiaru JP robi ``build_pros``."""
    words = pl.replace(IDSP, ' ').split()
    texts = [s for s in slots if not s[3]]
    n_lines, n_words = len(texts), len(words)
    if not n_words:
        return None
    if n_words < n_lines:                     # mniej słów niż linii: po jednym na linię
        fitted = [words[k] if k < n_words else '' for k in range(n_lines)]
    else:
        wl = [pros_width(w) for w in words]
        pre = [0]
        for w in wl:
            pre.append(pre[-1] + w)
        inf = float('inf')
        dp = [[inf] * (n_words + 1) for _ in range(n_lines + 1)]
        back = [[-1] * (n_words + 1) for _ in range(n_lines + 1)]
        dp[0][0] = 0.0
        for k in range(1, n_lines + 1):
            room = texts[k - 1][1] - (2 if texts[k - 1][2] else 0)
            for j in range(k, n_words + 1):
                for i in range(k - 1, j):
                    if dp[k - 1][i] == inf:
                        continue
                    w = pre[j] - pre[i] + (j - i - 1)
                    if w > room:
                        continue
                    c = dp[k - 1][i] + (0.0 if k == n_lines else float(room - w) ** 2)
                    if c < dp[k][j]:
                        dp[k][j], back[k][j] = c, i
        if dp[n_lines][n_words] == inf:
            return None
        fitted, j = [], n_words
        for k in range(n_lines, 0, -1):
            i = back[k][j]
            fitted.append(' '.join(words[i:j]))
            j = i
        fitted.reverse()
    out, it = [], iter(fitted)
    for _, _, indent, blank in slots:
        if blank:
            out.append(IDSP)
        else:
            t = next(it)
            out.append((IDSP + t) if indent and t else (t or IDSP))
    return out


def _pros_scroll(out, jp_lines, pl_lines):
    """Podróż scrolla (``modi`` prop. 10) = -(linie*12 + wysokość ``clip``).

    Wzór zweryfikowany na wszystkich polach ``scrl`` oryginału. Wartość jest
    przepisywana tylko, gdy wzór zgadza się z JP — inaczej format różni się od
    założonego i nie ruszamy nic."""
    s = out.find(b'scrl')
    if s < 0:
        return
    pos, m10 = s + 4, None
    while (j := out.find(b'modi', pos)) >= 0:
        if struct.unpack_from('<H', out, j + 4)[0] == 10:
            m10 = j
            break
        pos = j + 4
    if m10 is None:
        return
    c = out.find(b'clip', m10)
    if c < 0:
        return
    clip_h = struct.unpack_from('<h', out, c + 10)[0]
    if struct.unpack_from('<i', out, m10 + 10)[0] == -(jp_lines * 12 + clip_h):
        struct.pack_into('<i', out, m10 + 10, -(pl_lines * 12 + clip_h))


def build_pros(blob, views, rep):
    """Narracja prologu: pola ``rawt`` przełamane dokładnie jak JP, długości bloków
    ``text`` i podróż scrolla przeliczone na nowe linie."""
    arc = Archive(blob)
    jp_texts = {}
    for i, rec in enumerate(arc.recs):
        lst, pos = [], 0
        while (j := rec.find(b'rawt', pos)) >= 0:
            size = struct.unpack_from('<I', rec, j + 4)[0]
            lst.append(rec[j + 8:j + 8 + size].decode('cp932'))
            pos = j + 8 + size
        jp_texts[i] = lst
    by, n = {}, 0
    for e in views.of('00_narracje_prologu.md'):
        src = e['meta'].get('źródło', '')
        rec = int(re.search(r'rekord BanLZ\s*(\d+)', src)[1])
        nums = [int(x) for x in re.findall(r'\d+', re.search(r'rawt\s*([\d,\s]+)', src)[1])]
        slots = _pros_slots([jp_texts[rec - 1][f - 1] for f in nums])
        fitted = _pros_reflow(e['pl'], slots)
        if fitted is None:                    # nie mieści się: pole zostaje po japońsku
            rep.setdefault('pros_nie_miesci', []).append(dict(rec=rec, pola=nums))
            continue
        for fi, f in enumerate(nums):
            by[rec - 1, f] = '\n'.join(t for s, t in zip(slots, fitted) if s[0] == fi)
    for i, rec in enumerate(arc.recs):
        out, pos, f = bytearray(), 0, 0
        while (j := rec.find(b'rawt', pos)) >= 0:
            size, f = struct.unpack_from('<I', rec, j + 4)[0], f + 1
            d = rec[j + 8:j + 8 + size]
            seg = by.get((i, f))
            if seg is not None and seg.count('\n') == d.decode('cp932').count('\n'):
                enc = encode_pros(seg)
                if len(enc) <= size:          # dopełnienie do rozmiaru JP: nic nie rośnie
                    d = enc.ljust(size, b' ')
                    n += 1
                else:
                    rep.setdefault('pros_nie_miesci', []).append(dict(rec=i + 1, pola=[f]))
            elif seg is not None:
                rep.setdefault('pros_nie_miesci', []).append(dict(rec=i + 1, pola=[f]))
            delta = len(d) - size
            chunk = bytearray(rec[pos:j + 4])
            t = rec.rfind(b'text', pos, j)
            if t >= pos and rec.find(b'rawt', t, j) < 0:
                struct.pack_into('<I', chunk, t - pos + 4,
                                 struct.unpack_from('<I', chunk, t - pos + 4)[0] + delta)
            out += chunk + struct.pack('<I', len(d)) + d
            pos = j + 8 + size
        out += rec[pos:]
        if len(out) >= 20 and len(out) != len(rec):
            struct.pack_into('<I', out, 12, len(out) - 32)
            struct.pack_into('<I', out, 16, len(out) - 32)
            if len(out) >= 60:
                struct.pack_into('<I', out, 56,
                                 struct.unpack_from('<I', out, 56)[0] + len(out) - len(rec))
        seg1 = by.get((i, 1))
        if seg1 is not None and jp_texts[i]:
            _pros_scroll(out, jp_texts[i][0].count('\n') + 1, seg1.count('\n') + 1)
        arc.new[i] = bytes(out)
    rep['liczby']['MTV_PROS'] = {'pola': n}
    return arc


# ------------------------------------------------------------------ program gry
CODE_LO, DATA_HI, VA = 0x1A80, 0x34D700, 0x100000 - 0x1A80


def elf_refs(elf):
    """adres -> odwołania: ('w', pozycja) wskaźnik, ('c', pozycja lui, pozycja addiu, lui tylko dla niego)."""
    words = struct.unpack_from('<%dI' % ((DATA_HI - CODE_LO) // 4), elf, CODE_LO)
    refs, users, regs = defaultdict(list), Counter(), {}
    for i, w in enumerate(words):
        at = CODE_LO + 4 * i
        if 0x100000 < w < DATA_HI + VA:
            refs[w].append(('w', at))
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if op == 15:
            regs[rt] = (imm, at)
            continue
        for r in {rs, rt}:
            if r in regs and at - regs[r][1] <= 256 and not (r == rt and op >= 8 and rs != r and op < 40):
                users[regs[r][1]] += 1
        if op == 9 and rs in regs and at - regs[rs][1] <= 256:
            refs[(regs[rs][0] << 16) + imm - (imm >> 15 << 16)].append(('c', regs[rs][1], at))
        if 8 <= op < 40 and rt in regs and op not in (15,):
            regs.pop(rt)                      # rejestr nadpisany
    return {k: [r + (users[r[1]] == 1,) if r[0] == 'c' else r for r in v] for k, v in refs.items()}


TERRAIN = {c.encode('cp932') for c in '空陸海水宇一'}
LONG_OK = {'セツコ'}                       # imię bohaterki ma bufor na nazwę wpisaną przez gracza
COPY = {0x1A0D88, 0x1A07A8, 0x1A0980}      # strcpy, sprintf, strcat


def copied(elf, refs):
    """'kopia', 'tablica' albo '' (napis idzie prosto do rysowania).

    Gra przepisuje część napisów do pól obiektów mających dokładnie rozmiar
    oryginału: grupa krwi ma pole 7 B i ósmy bajt wysypuje grę.
    """
    kind = '' if refs else 'tablica'
    for r in refs:
        if r[0] == 'w':
            kind = kind or 'tablica'
            continue
        for at in [r[2] - 4, *range(r[2], r[2] + 56, 4)]:
            w = struct.unpack_from('<I', elf, at)[0]
            if w >> 26 == 3:
                if (w & 0x3FFFFFF) << 2 in COPY:
                    return 'kopia'
                break
            if at > r[2] and (w >> 26 in (4, 5) or w >> 26 == 0 and w & 63 == 8):
                break
    return kind


def build_elf(elf, orig, views, rep, spare):
    """Napisy w miejscu; dłuższe przenoszone w wolne ogony skróconych, z przepięciem odwołań."""
    out, refs, stat = bytearray(elf), elf_refs(orig), Counter()
    todo, tails, pos = [], [], 0x2F0000
    while pos < DATA_HI:
        end = orig.index(b'\0', pos)
        raw = orig[pos:end]
        if len(raw) > 1:
            try:
                text = raw.decode('cp932')
            except UnicodeDecodeError:
                text = ''
            if text and JP.search(text) and not any(ord(c) < 32 and c not in '\n\t' for c in text):
                nxt = end
                while orig[nxt] == 0:
                    nxt += 1
                if nxt + VA not in refs:      # zera za wyrównaniem to już dane programu
                    nxt = min(nxt, pos + (end - pos + 8 & ~7))
                used = refs.get(pos + VA, [])
                if len(raw) < 4:              # dwa bajty to zwykle przypadek; tekst musi być używany i wyrównany
                    slots = [orig[pos + 8 * k:pos + 8 * k + 8].rstrip(b'\0') for k in range(-3, 4)]
                    terrain = text in '空陸海水宇一' and sum(x in TERRAIN for x in slots) >= 3      # szereg znaków terenu obok siebie
                    pl = (views.signs.get(text) or views.find(text)) if (used or terrain) and pos % 8 == 0 else None
                else:
                    pl = views.find(text)
                if not pl and used and re.fullmatch('[空陸海水宇一]{2,4}', text):    # typy ruchu, np. 空陸
                    pl = ''.join(views.signs.get(c, 'ー') for c in text)
                if pl and re.fullmatch(r'(?:.\n)+.', text) and '\n' not in pl:      # etykieta pisana pionowo
                    pl = '\n'.join(pl.replace('.', '')[:text.count('\n') + 1])
                if pl:
                    code = lambda t: encode_menu(brackets(text, fit(text, t, rep, 'ELF')), fmt='%' in text)
                    enc, kind = code(pl), copied(orig, used)
                    if kind and len(enc) > len(raw):
                        opts = [views.short.get(norm(text), pl), pl.rstrip('.')]
                        enc = next((c for c in map(code, opts) if len(c) <= len(raw)), enc)
                        if len(enc) > len(raw):
                            rep['program_dluzsze'].append(dict(jp=text, pl=pl, bajty=[len(raw), len(enc)], gdzie=kind))
                            if kind == 'kopia' and text not in LONG_OK:
                                pos = end + 1
                                continue
                    if sorted(PRINTF.findall(raw)) != sorted(PRINTF.findall(enc)):
                        rep['program_format'].append(dict(jp=text, pl=pl, powod='inne pola %'))
                    elif PRINTF.search(raw) and len(enc) > len(raw):      # bufor sprintf bywa na styk
                        rep['program_format'].append(dict(jp=text, pl=pl, powod=f'{len(enc)} B zamiast {len(raw)}'))
                    else:
                        todo.append((pos, enc, nxt - pos, text, pl))
                else:
                    rep['program_bez_przekladu'][text] += 1
        pos = end + 1
    far = []
    for at, enc, slot, text, pl in todo:
        if len(enc) < slot:
            out[at:at + slot] = enc.ljust(slot, b'\0')
            a = (at + len(enc) + 4) & ~3
            if at + slot - a >= 8:
                tails.append([a + VA, at + slot - a])
            stat['w miejscu'] += 1
        else:
            far.append((at, enc, text, pl))
    # COMPDATA siedzi w RAM na stałe; wolny koniec jego puli przyjmie resztę
    tails.append([COMP_BASE + spare[0], spare[1] - spare[0]])
    extra = {}
    hi = lambda a: a + 0x8000 >> 16
    for at, enc, text, pl in sorted(far, key=lambda f: -len(f[1])):
        r = refs.get(at + VA, [])
        fits = [t for t in tails if t[1] > len(enc) and all(
            x[0] == 'w' or hi(t[0]) == hi(at + VA) or x[3] for x in r)]
        if not r or not fits:
            rep['program_za_dlugie'].append(dict(jp=text, pl=pl, bajty=len(enc), odwolan=len(r)))
            continue
        t = min(fits, key=lambda f: f[1])
        new, size = t[0], (len(enc) + 4) & ~3
        t[0], t[1] = new + size, t[1] - size
        if new >= COMP_BASE:
            extra[new - COMP_BASE] = enc
        else:
            out[new - VA:new - VA + size] = enc.ljust(size, b'\0')
        for x in r:
            if x[0] == 'w':
                struct.pack_into('<I', out, x[1], new)
            else:
                struct.pack_into('<H', out, x[1], hi(new))
                struct.pack_into('<H', out, x[2], new & 0xFFFF)
        stat['przeniesione'] += 1
    rep['liczby']['SLPS_258.87'] = dict(stat)
    return bytes(out), extra


# ------------------------------------------------------------------------ całość
def build(iso, plan_path, views_dir, out, report, log=print):
    t0 = time.time()
    d = disc.Disc(iso)
    orig = d.check()
    log('[OK] To jest oryginalne Super Robot Wars Z (SLPS-25887).')
    views = Views(views_dir)
    plan = json.loads(Path(plan_path).read_text(encoding='utf-8'))['rows']
    rep = defaultdict(Counter, liczby={}, cytaty_bloki={}, **{k: [] for k in (
        'sceny_nie_miesci', 'sceny_bez_wskaznika', 'cytaty_za_dlugie', 'streszczenia_za_dlugie', 'program_format', 'program_dluzsze', 'program_za_dlugie', 'pros_nie_miesci')})
    elf = font.patch_elf(orig)
    log('[1/8] Czcionka z polskimi literami')
    m = {}
    comp = bytes(next(iter(banlz.decompress_all(d.read('DATA/COMPDATA.BN'))))[1])
    pt = Archive(d.read('DATA/MTVZKNPT.BIN'))
    ids = speaker_ids(comp, pt.recs)
    arcs = {}
    log('[2/8] Sceny (to trwa najdłużej)')
    arcs['DATA/STAGE.BIN'] = build_stage(d.read('DATA/STAGE.BIN'), plan, views, ids, rep)
    log('[3/8] Nazwy, bronie, opisy')
    comp, spare = build_compdata(d.read('DATA/COMPDATA.BN'), views, ids, rep)
    log('[4/8] Kwestie bitewne')
    m['BTL/SRVC.BIN'], m['BTL/SRVC.SEG'] = build_srvc(d.read('BTL/SRVC.BIN'), d.read('BTL/SRVC.SEG'), views, rep)
    log('[5/8] Encyklopedia')
    for k in ('PT', 'RT', 'KW'):
        arcs[f'DATA/MTVZKN{k}.BIN'] = build_zkn(d.read(f'DATA/MTVZKN{k}.BIN'), views, rep, k)
    log('[6/8] Mapy, streszczenia, prolog, napisy programu')
    m['MAP/MAPNAME.BIN'] = build_mapname(d.read('MAP/MAPNAME.BIN'), views, rep)
    arcs['DATA/HSFC.BIN'] = build_hsfc(d.read('DATA/HSFC.BIN'), views, rep)
    arcs['DATA/MTV_PROS.BIN'] = build_pros(d.read('DATA/MTV_PROS.BIN'), views, rep)
    elf, extra = build_elf(elf, orig, views, rep, spare)
    m['DATA/COMPDATA.BN'] = pack_compdata(comp, extra)
    log('[7/8] Pakowanie')
    hb = d.read('HEDBDY/HB.BIN')
    for name, arc in arcs.items():
        m[name], tables = arc.build(name)
        for what, (old, new) in zip(('pozycji', 'rozmiarów'), tables):
            elf, a = disc.relocate_table(elf, old, new)
            hb, b = disc.relocate_table(hb, old, new)
            # rozmiary scen gra bierze z samego rekordu (stały bufor 1 MB)
            if a + b == 0 and (what, name) != ('rozmiarów', 'DATA/STAGE.BIN'):
                raise BuildError(f'{name}: nie znaleziono w grze tablicy {what} rekordów')
    m['HEDBDY/HB.BIN'], m[disc.ELF] = hb, elf
    if out:
        log('[8/8] Zapis nowego ISO')
        rep['liczby']['obraz'] = disc.write_iso(d, out, m, log)
    rep = {'wersja': VERSION, 'czas_s': round(time.time() - t0), **{
        k: (dict(v.most_common()) if isinstance(v, Counter) else v) for k, v in rep.items()}}
    Path(report).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    return rep, m


OPIS = {
    'sceny_bez_przekladu': 'napisy scen bez polskiego tekstu (końcówka fabuły i drobiazgi)',
    'cytaty_bez_przekladu': 'kwestie bitewne bez polskiego tekstu',
    'encyklopedia_bez_przekladu': 'pola encyklopedii bez polskiego tekstu',
    'streszczenia_bez_przekladu': 'wiersze streszczeń odcinków bez polskiego tekstu',
    'sceny_nie_miesci': 'dialogi ucięte, bo nie mieszczą się w oknie',
    'cytaty_za_dlugie': 'kwestie bitewne pominięte jako za długie',
    'streszczenia_za_dlugie': 'streszczenia pominięte jako za długie',
    'program_format': 'napisy programu pominięte ze względu na bezpieczeństwo',
    'pros_nie_miesci': 'pola narracji prologu zostawione po japońsku, bo polski tekst nie mieści się w liniach oryginału',
}


def free_name(folder, stem, ext):
    """Pierwsza wolna nazwa; nigdy nie nadpisujemy wcześniejszego wyniku."""
    path, n = Path(folder) / f'{stem}{ext}', 2
    while path.exists():
        path, n = Path(folder) / f'{stem}_{n}{ext}', n + 1
    return path


def main():
    base = HERE.parent
    data = base / 'translation' if (base / 'translation').is_dir() else newest(base / 'translations')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', required=True, help='oryginalne ISO (tylko do odczytu)')
    ap.add_argument('--out', help='dokładna nazwa nowego ISO')
    ap.add_argument('--folder', help='folder wyników; nazwa ISO dobierana tak, żeby niczego nie nadpisać')
    ap.add_argument('--plan', default=data / 'patch-plan.json')
    ap.add_argument('--widoki', default=data / 'widoki')
    ap.add_argument('--raport', help='plik raportu (domyślnie obok ISO)')
    ap.add_argument('--sprawdz', action='store_true', help='wszystko policz, ale nie zapisuj ISO')
    a = ap.parse_args()
    out = Path(a.out) if a.out else None
    if a.folder:
        Path(a.folder).mkdir(parents=True, exist_ok=True)
        out = out or free_name(a.folder, f'SRW_Z_PL_v{VERSION}', '.iso')
    if a.sprawdz:
        out = None
    elif not out:
        raise SystemExit('[X] Podaj --out albo --folder (albo --sprawdz).')
    report = a.raport or (out.with_name(out.stem + '_raport.json') if out else 'build_report.json')
    try:
        if out:
            need, have = Path(a.iso).stat().st_size, shutil.disk_usage(out.parent).free
            if have < need:
                raise SystemExit(f'[X] Za mało miejsca na dysku: potrzeba {need >> 20} MB, jest {have >> 20} MB.')
        rep, _ = build(a.iso, a.plan, a.widoki, out, report)
    except (disc.DiscError, OSError) as e:
        raise SystemExit(f'[X] {e}')
    n = rep['liczby']
    print(f"\n  Dialogi: {n['STAGE']['kwestie']}, kwestie bitewne: {n['SRVC']['kwestie']}, "
          f"nazwy i opisy: {n['COMPDATA']['napisy']}, napisy programu: {n['SLPS_258.87']['w miejscu'] + n['SLPS_258.87']['przeniesione']}")
    print('  Zostaje po japońsku albo wymaga uwagi (lista w raporcie):')
    for k, v in rep.items():
        if k in OPIS and v:
            print(f'   - {OPIS[k]}: {len(v)}')
    if out:
        print(f'\n[OK] Gotowe ISO: {out}')
    print(f'[OK] Raport: {report}')


if __name__ == '__main__':
    main()
