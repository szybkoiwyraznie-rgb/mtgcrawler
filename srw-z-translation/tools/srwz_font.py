#!/usr/bin/env python3
"""Polska czcionka połówkowa w programie gry i kodowanie tekstu.

Gra ma tylko znaki pełnej szerokości. Łaty ``patch_renderer`` i
``patch_hwfont`` (vendor/retro-trans, MIT) dokładają litery 12 px;
kształty są z DejaVu Sans Mono Bold (``srwz_atlas_pl.bin``), z polskimi
ogonkami i dziewięcioma znakami, które inaczej wychodzą podwójnie szerokie.

Każdy glif ma dwa kody. Dialogi: 0x8540+n, stałe 12 px co 13 px, dokładnie
tak jak w wersji zatwierdzonej przez właściciela. Menu: 0x85A0+n, szerokość
równa połowie znaku japońskiego przy bieżącym rozmiarze pisma; dzięki temu
polski napis o N kolumnach zajmuje tyle miejsca co N/2 znaków japońskich.

Dwa czytniki tekstu w grze:

* **dialog** (``setText``): ASCII 1 B, polskie litery jako zarezerwowane
  znaki ASCII (``ą`` = ``\\\\``), więc prawdziwe ``+ & * [ ]`` muszą iść jako
  znaki pełnej szerokości;
* **menu** (``0x13A290``): bajty 0x2E-0x3D to kody sterujące, dlatego cyfry
  i kropka idą jako prywatne kody 2-bajtowe, tak samo Ó i Ś.
"""
from __future__ import annotations

import importlib.util
import re
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE.parent / 'vendor' / 'retro-trans' / 'tools'
ATLAS = HERE / 'srwz_atlas_pl.bin'
HW_BASE = 0x8540
PUNCT = '."\'!,-?'
PL = 'ĄĆĘŁŃÓŚŹŻąćęłńóśźż'
RESERVED = '@#&*+<=>[\\]^_`{|}~'
EXTRA = '…():%+/=;'
GLYPHS = PUNCT + '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz' + PL + EXTRA
CODE = {ch: bytes(divmod(HW_BASE + i, 256)) for i, ch in enumerate(GLYPHS)}
MENU = {ch: bytes(divmod(HW_BASE + 96 + i, 256)) for i, ch in enumerate(GLYPHS)}
ITALIC_SITE = 0x13AE5C       # pismo pochyłe ma osobną ścieżkę rysowania
FLIP_SITE = 0x13AAB4         # decyzja strony cache blita (SLOT_Y < 0xF0)
FLIP_BACK = 0x13AAE0
WRAP_SITE = 0x13AA2C         # test wyczerpania cache blita (SLOT_Y < 0x1E0)
WRAP_BACK = 0x13AA68
SPACE = 0x8640               # odstęp w menu: pusty rząd, nic nie rysuje
THIN = '\u2009'             # węższy odstęp w dialogach (11 zamiast 13 px)
DIALOG_PL = {p: r.encode() for p, r in zip(PL, RESERVED)}
SIMPLE = {'„': '"', '”': '"', '“': '"', '’': "'", '‘': "'", '–': '-', '—': '-', '\u00a0': ' ',
          '％': '%', '（': '(', '）': ')', '：': ':', '＋': '+', '／': '/', '！': '!', '？': '?', '～': '-'}
MARKUP = re.compile(r'<-?\d+>|\{[.-=]\}')   # {:} to surowy kod sterujący czytnika menu
PRINTF = re.compile(r'%%|%[-+0 #]*\d*(?:\.\d+)?l*[a-zA-Z]|<-?\d+>|\{[.-=]\}')


class EncodeError(ValueError):
    pass


def _wide(ch):
    try:
        return (chr(ord(ch) + 0xFEE0) if ' ' < ch < '\x7f' else ch).encode('cp932')
    except UnicodeEncodeError:
        raise EncodeError(f'znaku {ch!r} nie ma w czcionce') from None


def encode_dialog(text: str) -> bytes:
    out, i = bytearray(), 0
    while i < len(text):
        m = MARKUP.match(text, i)
        if m:
            out += m.group().strip('{}').encode()
            i = m.end()
            continue
        ch = SIMPLE.get(text[i], text[i])
        i += 1
        if ch == THIN:
            out += bytes(divmod(SPACE, 256))
        elif ch in DIALOG_PL:
            out += DIALOG_PL[ch]
        elif ch in RESERVED or ch in '…%' or 0x2E <= ord(ch) <= 0x3D:   # historia dialogów czyta kody sterujące menu
            out += CODE.get(ch) or _wide(ch)
        elif ch < '\x7f':
            out += ch.encode()
        else:
            out += _wide(ch)
    return bytes(out)


def encode_menu(text: str, fmt: bool = False, quote: bool = False) -> bytes:
    """``fmt``: napis jest formatem printf, więc ``%d``/``%2d`` zostają bajt w bajt.

    Samodzielny ``%`` zawsze idzie jako glif, nigdy jako ASCII, żeby gra nie
    wzięła go za początek formatu.
    """
    out, i = bytearray(), 0
    keep = PRINTF if fmt else MARKUP
    while i < len(text):
        m = keep.match(text, i)
        if m:
            out += m.group().strip('{}').encode()
            i = m.end()
            continue
        ch = SIMPLE.get(text[i], text[i])
        i += 1
        one = DIALOG_PL.get(ch, b'<')
        if one not in b'<=' and not (quote and one == b'\\'):
            out += one                        # 16 z 18 polskich liter mieści się w bajcie
        elif ch in PL or ch in RESERVED or ch in '…%' or 0x2E <= ord(ch) <= 0x3D:
            out += MENU.get(ch) or _wide(ch)
        elif ch < '\x7f':
            out += ch.encode()
        else:
            out += _wide(ch)
    return bytes(out)


def encode_quote(text: str) -> bytes:
    """Kwestia bitewna: podział wiersza to dosłowne ``\\n`` (dwa znaki)."""
    return b'\\n'.join(encode_menu(t.strip(), quote=True) for t in re.split(r'\\n|\n', text))


def encode_pros(text: str) -> bytes:
    """Narracja prologu (MtV_ProS, viewer vpro) — kodowanie MENU (jak v1.6).

    Każda litera/znak z atlasu idzie 2-bajtowym kodem MENU (0x85A0+); spacja
    i ``\n`` pojedynczym bajtem, reszta pełnoszerokim SJIS. Oryginał JP ma
    wyłącznie znaki pełnej szerokości; atlas menu skaluje się do połowy bieżącego
    glifu, więc 42 litery PL zajmują tyle co 21 kanji, a szerokość linii liczy
    ``width``/``cols`` (glify atlasu = 1 kolumna).

    W v1.7 próbowano kodowania upstream retro-trans (ASCII 1 bajtem, polskie
    litery bajtem DIALOG_PL, dopełnianie spacjami do rozmiaru JP). Właściciel
    zgłosił z PCSX2, że jest DUŻO gorzej: akapity wjeżdżają od samego dołu
    marginesu zamiast ~20 px nad dolną krawędzią, tekst zatrzymuje się
    w połowie słowa („stwor”), po scrollu do połowy ekranu dopisuje się reszta
    („zyli. Reszta…”), każdy nowy wers dopisuje się nagle w połowie ekranu,
    a góra znika skokami po jednym wersie w 1/3 ekranu od góry. v1.8 wraca
    więc do kodowania v1.6 (pola mogą rosnąć); przyczyna rozjazdu viewera
    (measure vs advance, paginacja) jest przedmiotem dalszej analizy ELF.
    """
    out = bytearray()
    for ch in text:
        ch = SIMPLE.get(ch, ch)
        if ch == '\n':
            out.append(0x0A)
        elif ch in MENU:
            out += MENU[ch]
        elif ch == ' ':
            out.append(0x20)
        else:
            out += _wide(ch)
    return bytes(out)


def pros_width(text: str) -> int:
    """Szerokość linii narracji w kolumnach połówkowych — model upstream.

    Zgodna z `encode_pros`: ASCII i polskie litery = 1 kolumna (Ó/Ś liczone
    ostrożnie jako 2, bo idą kodem MENU), znaki 0x2E–0x3D emitowane
    pełnoszeroko = 2 kolumny, U+3000 i pozostałe znaki pełnoszerokie = 2.
    (Odpowiednik `cols()` upstream z `patch_mtvpros.py`, z polskimi literami
    liczonymi jak ASCII.)
    """
    n = 0
    for ch in text:
        ch = SIMPLE.get(ch, ch)
        if ch == '\n':
            continue
        elif ch in 'ÓŚ':
            n += 2
        elif ch in PL or ch == '…' or (ord(ch) < 0x80 and not 0x2E <= ord(ch) <= 0x3D):
            n += 1
        else:
            n += 2
    return n


def decode(data: bytes) -> str:
    """Odwrotność obu kodowań, do kontroli i raportów."""
    back = {v: k for t in (CODE, MENU) for k, v in t.items()}
    out, i = [], 0
    while i < len(data):
        two = data[i:i + 2]
        if two in back:
            out.append(back[two])
            i += 2
        elif data[i] >= 0x81 and not 0xA0 <= data[i] < 0xE0:
            out.append(two.decode('cp932', 'replace'))
            i += 2
        else:
            c = chr(data[i])
            out.append(PL[RESERVED.index(c)] if c in RESERVED else c)
            i += 1
    return ''.join(out)


def width(text: str) -> int:
    """Szerokość w kolumnach okna dialogu (1 kolumna = 12 px)."""
    n = 0
    for ch in text:
        ch = SIMPLE.get(ch, ch)
        n += 1 if ch in CODE or ch in (' ', THIN) else 2
    return n


def _load(name):
    spec = importlib.util.spec_from_file_location('srwz_' + name, VENDOR / (name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Haki MIPS. Miejsca zaczepienia i konwencje rejestrów: vendor patch_hwfont.py.
def _bhook(hw, atlas):
    """Przed zapisem glifu: szerokość i wbicie kształtu do czcionki w RAM."""
    a = hw.Asm(hw.BHOOK)
    a.lui('t1', 0x7000)
    a.lhu('t0', 0x60, 't1')
    a.xori('t2', 't0', SPACE)
    a.bnez('t2', 'glif'); a.nop()
    a.sh('zero', 0xc, 's0')                     # odstęp menu: zerowa szerokość
    a.li('t2', 0xA7); a.sb('t2', 0x13, 's0')
    a.lb('t2', 0x50, 's1'); a.sb('t2', 0x1c, 's0')
    a.jr('ra'); a.nop()
    a.label('glif')
    a.ori('t1', 'zero', HW_BASE)
    a.subu('t1', 't0', 't1')
    a.sltiu('t2', 't1', 192)
    a.beqz('t2', 'obcy'); a.nop()
    a.li('t2', 0xA7); a.sb('t2', 0x13, 's0')
    a.lb('t2', 0x50, 's1'); a.sb('t2', 0x1c, 's0')
    a.sltiu('t9', 't1', 96)
    a.bnez('t9', 'dialog'); a.li('t3', 12)      # (delay)
    a.lhu('t3', 0xc, 's0'); a.addiu('t3', 't3', 1); a.srl('t3', 't3', 1)
    a.sltiu('t9', 't3', 13)                     # nigdy szerzej niż glif źródłowy
    a.bnez('t9', 'dialog'); a.nop()
    a.li('t3', 12)
    a.label('dialog')
    a.sh('t3', 0xc, 's0')
    a.sll('t3', 't1', 8); a.sll('t5', 't1', 5); a.addu('t3', 't3', 't5')      # *288
    a.lui('t4', (hw.FONTPTR + 0x8000) >> 16)
    a.lw('t4', hw.FONTPTR - (((hw.FONTPTR + 0x8000) >> 16) << 16), 't4')
    a.beqz('t4', 'koniec'); a.nop()             # czcionka jeszcze niewczytana
    a.lui('t5', hw.LATIN_OFF >> 16); a.ori('t5', 't5', hw.LATIN_OFF & 0xFFFF)
    a.addu('t4', 't4', 't5'); a.addu('t4', 't4', 't3')
    # Cache stempli: kształt wbija się raz na indeks glifu (maska bitowa
    # w cave + sentynek 0xA7 w ostatnim bajcie komórki czcionki; reload
    # czcionki przez grę kasuje sentynek, więc glif stempluje się ponownie).
    # Bez tego każdy glif PL płaci pełną pętlę 24 wierszy przy każdym
    # renderze — pole narracji to ~1800 glifów, JP pomija stemplowanie.
    maska = hw.CAVE + 0x508
    a.lui('t8', maska >> 16); a.ori('t8', 't8', maska & 0xFFFF)
    a.lw('t9', 24, 't8'); a.lui('at', 0x504C); a.ori('at', 'at', 0x4D31)  # magic "PLM1"
    a.beq('t9', 'at', 'maska_ok'); a.nop()
    for o in (0, 4, 8, 12, 16, 20):
        a.sw('zero', o, 't8')
    a.lui('at', 0x504C); a.ori('at', 'at', 0x4D31); a.sw('at', 24, 't8')
    a.label('maska_ok')
    a.srl('t9', 't1', 3); a.addu('t9', 't9', 't8'); a.lbu('at', 0, 't9')
    a.andi('t5', 't1', 7); a.srlv('t7', 'at', 't5'); a.andi('t7', 't7', 1)
    a.li('at', 7); a.subu('at', 'at', 't5')
    a.li('t5', 0x80); a.srlv('at', 't5', 'at')   # at = 1 << (idx & 7) (Asm nie ma sllv)
    a.lbu('t5', 0, 't9'); a.or_('t5', 't5', 'at'); a.sb('t5', 0, 't9')
    a.beqz('t7', 'stempluj'); a.nop()
    a.lbu('t9', 287, 't4'); a.xori('t9', 't9', 0xA7)
    a.beqz('t9', 'koniec'); a.nop()
    a.label('stempluj')
    a.sltiu('t9', 't1', 96)
    a.bnez('t9', 'ksztalt'); a.addu('t2', 't1', 'zero')
    a.addiu('t2', 't1', -96)
    a.label('ksztalt')
    a.sll('t3', 't2', 6); a.sll('t6', 't2', 3); a.addu('t3', 't3', 't6')      # *72
    a.lui('t5', atlas >> 16); a.ori('t5', 't5', atlas & 0xFFFF)
    a.addu('t5', 't5', 't3')
    a.li('t7', 24)
    a.label('wiersz')
    a.lbu('t1', 0, 't5'); a.sll('t1', 't1', 16)
    a.lbu('t2', 1, 't5'); a.sll('t2', 't2', 8)
    a.or_('t1', 't1', 't2')
    a.lbu('t2', 2, 't5'); a.or_('t0', 't1', 't2')
    a.li('t8', 22); a.li('t6', 0)
    a.label('para')
    a.srlv('t2', 't0', 't8'); a.andi('t2', 't2', 3)
    a.sll('t9', 't2', 2); a.addu('t2', 't9', 't2')
    a.addiu('t8', 't8', -2)
    a.srlv('t9', 't0', 't8'); a.andi('t9', 't9', 3)
    a.sll('t1', 't9', 2); a.addu('t9', 't1', 't9')
    a.sll('t9', 't9', 4); a.or_('t2', 't2', 't9')
    a.addu('t1', 't4', 't6'); a.sb('t2', 0, 't1')
    a.addiu('t6', 't6', 1); a.addiu('t8', 't8', -2)
    a.sltiu('t1', 't6', 6)
    a.bnez('t1', 'para'); a.nop()
    a.sb('zero', 6, 't4')                       # styk z prawą połową komórki
    a.addiu('t4', 't4', 12); a.addiu('t5', 't5', 3); a.addiu('t7', 't7', -1)
    a.bnez('t7', 'wiersz'); a.nop()
    a.li('t9', 0xA7); a.sb('t9', -1, 't4')      # sentynek cache stempli (bajt 287 komórki)
    a.beq('zero', 'zero', 'koniec'); a.nop()
    a.label('obcy')
    a.lb('t1', 0x50, 's1'); a.sb('t1', 0x1c, 's0')
    a.sb('zero', 0x13, 's0')
    a.label('koniec')
    # Kod blita po powrocie czyta pióro spod $at: 0x13AB70 ``lh a0, 0x30(at)``
    # (bazę scratchpada ustawia ``lui at, 0x7000`` z 0x13AB44). Cache stempli
    # używa $at jako rejestru pomocniczego (Asm nie ma sllv), więc na wyjściu
    # musi je przywrócić — inaczej gra czyta z 0x32 zamiast 0x70000030
    # (wykryte emulacją MIPS: v1.12 zostawiało $at = 2).
    a.jr('ra'); a.lui('at', 0x7000)
    return a


def _sadv(hw, base):
    """Przesunięcie pióra. v1 = odstęp znaku pełnej szerokości, a0 = pióro."""
    a = hw.Asm(base)
    a.sw('t0', -0x10, 'sp')
    a.lui('at', 0x7000); a.lhu('t0', 0x60, 'at')
    a.xori('at', 't0', 0x8140); a.beqz('at', 'trzynascie'); a.nop()
    a.xori('at', 't0', SPACE); a.beqz('at', 'polowa'); a.nop()
    a.ori('at', 'zero', HW_BASE); a.subu('t0', 't0', 'at')
    a.sltiu('at', 't0', 192); a.beqz('at', 'gotowe'); a.nop()
    a.sltiu('at', 't0', 96); a.bnez('at', 'trzynascie'); a.nop()
    a.label('polowa')
    a.addiu('v1', 'v1', 1); a.srl('v1', 'v1', 1)
    a.beq('zero', 'zero', 'gotowe'); a.nop()
    a.label('trzynascie')
    a.li('v1', 13)
    a.label('gotowe')
    a.addu('v1', 'a0', 'v1')
    a.lw('t0', -0x10, 'sp')
    a.jr('ra'); a.lui('at', 0x7000)
    return a


def _adv2(hw, base):
    """Pen-1 blita = alokator slotów cache glifów (advance 0x18/glyph).

    Bez tego hooka długie linie narracji (42 glify PL) przepalają po 2 rzędy
    slotów (rząd = 504 jednostki), alokator wyczerpuje cache w środku bloku
    i viewer staje w połowie słowa / dopisuje resztę po czasie / kasuje górę
    przy ponownym użyciu slotów (raport właściciela dla v1.7, obecne też
    w v1.6). Dla naszych kodów (CODE/MENU atlasu, SPACE, pełnoszeroka spacja)
    advance = 12 jak w upstream `build_adv2` z patch_hwfont.py; reszta bez zmian.
    """
    a = hw.Asm(base)
    a.sw('t0', -0x10, 'sp')
    a.lui('at', 0x7000); a.lhu('t0', 0x60, 'at')
    a.xori('at', 't0', SPACE); a.beqz('at', 'pol'); a.nop()
    a.ori('at', 'zero', HW_BASE); a.subu('at', 't0', 'at')
    a.sltiu('at', 'at', 192); a.bnez('at', 'pol'); a.nop()
    a.addiu('v0', 'v0', 0x18)
    a.beq('zero', 'zero', 'koniec'); a.nop()
    a.label('pol')
    a.addiu('v0', 'v0', 0x0C)
    a.label('koniec')
    a.lw('t0', -0x10, 'sp')
    a.jr('ra'); a.lui('at', 0x7000)             # delay: przywraca $at (oryginalny lui w ADV_SITE2 jest wyzerowany)
    return a


def _fliphook(hw, base):
    """Cache glifów jako jedna tekstura: zawsze strona A (bajt 0x24, srcY=SLOT_Y).

    Stock przy SLOT_Y >= 0xF0 przełącza na drugą stronę cache (bajt 0x2C,
    srcY-0xF0). W naszym pipeline po ~210 glifach (10 rzędów x 21) sampling
    po flipie się rozjeżdża — objaw właściciela: poprawne dwa akapity, potem
    skok w połowie ekranu i zmiana wyglądu czcionek. JP w prologu prawie
    nigdy nie flipuje (packują się tylko znaki 0x81xx, ~1-2 na linię), więc
    ścieżka flipu w oryginale jest praktycznie nietestowana. PL packuje
    każdy glif, więc flip następuje w środku każdego dłuższego bloku.
    """
    a = hw.Asm(base)
    a.sh('v1', 2, 's0')                      # srcY = SLOT_Y bez -0xF0
    a.li('v0', 0x24); a.sb('v0', 0x11, 's0') # strona A, jak stockowy gałąź <0xF0
    a.j(FLIP_BACK); a.nop()
    return a


def _wraphook(hw, base):
    """Wyczerpanie cache (SLOT_Y >= 0x1E0): zawiń pióra do zera zamiast gubić glif.

    Stock w tym miejscu po prostu nie emituje vertexu (glif znika z ekranu),
    co przy długich blokach PL daje dziury w tekście. Zawinięcie nadpisuje
    najstarsze sloty; viewer rysuje stronę od świeżych piór, więc sloty
    zdążają się przepisać przed użyciem. $at = 0x70000000 z delay-slotu
    site'a (lui na 0x13AA30 wykonuje się przed skokiem do hooka).
    """
    a = hw.Asm(base)
    a.lhu('v0', 0x2e, 'at')                   # SLOT_Y
    a.sltiu('v0', 'v0', 0x1e0); a.bnez('v0', 'alloc'); a.nop()
    a.sh('zero', 0x2e, 'at'); a.sh('zero', 0x2c, 'at')
    a.label('alloc')
    a.j(WRAP_BACK); a.nop()
    return a


def _fhook(hw, base):
    """Połowa komórki źródła tylko dla naszych glifów (znacznik i szerokość do 12)."""
    a = hw.Asm(base)
    a.lbu('at', 0x13, 'a3'); a.xori('at', 'at', 0xA7); a.sll('at', 'at', 8)
    a.lhu('t6', 0xc, 'a3'); a.or_('at', 'at', 't6'); a.sltiu('at', 'at', 13)
    a.addiu('t3', 't0', 0x17); a.addiu('t6', 't0', 0x0B)
    a.movn('t3', 't6', 'at')
    a.sll('at', 'at', 4); a.subu('t4', 't4', 'at')     # od zerowej kolumny: W i m są pełnej szerokości
    a.j(hw.F2_BACK); a.addiu('t6', 't2', 0x17)
    return a


def _ihook(hw, base):
    """To samo co _fhook, dla pisma pochyłego (wolne są tu tylko at i t3)."""
    a = hw.Asm(base)
    a.lbu('at', 0x13, 'a3'); a.xori('at', 'at', 0xA7); a.sll('at', 'at', 8)
    a.lhu('t3', 0xc, 'a3'); a.or_('at', 'at', 't3'); a.sltiu('at', 'at', 13)
    a.sll('t3', 'at', 4); a.subu('s2', 's2', 't3')
    a.sll('t3', 'at', 3); a.sll('at', 'at', 2); a.addu('at', 'at', 't3')
    a.subu('t3', 't0', 'at')
    a.j(ITALIC_SITE + 8); a.addiu('t3', 't3', 0x17)
    return a


def _mhook(hw, base):
    """Czytnik menu bierze bajty parami; ASCII rozplata i zamienia na kody menu."""
    a = hw.Asm(base)
    a.srl('t1', 'v0', 8); a.addiu('t2', 't1', -0x20)
    a.sltiu('t3', 't2', 0x5F); a.beqz('t3', 'koniec'); a.nop()
    a.sll('t2', 't2', 1)
    a.lui('t3', hw.TBL >> 16); a.ori('t3', 't3', hw.TBL & 0xFFFF)
    a.addu('t3', 't3', 't2')
    a.lbu('t4', 0, 't3'); a.lbu('t2', 1, 't3')
    a.sll('t4', 't4', 8); a.or_('v0', 't4', 't2')
    a.addiu('s4', 's4', -1)
    a.xori('t2', 'v0', 0x8140); a.bnez('t2', 'litera'); a.nop()
    a.ori('v0', 'zero', SPACE)
    a.beq('zero', 'zero', 'zapis'); a.nop()
    a.label('litera')
    a.ori('t2', 'zero', HW_BASE); a.subu('t2', 'v0', 't2')
    a.sltiu('t2', 't2', 96); a.beqz('t2', 'zapis'); a.nop()
    a.addiu('v0', 'v0', 96)
    a.label('zapis')
    a.lui('at', 0x7000); a.sh('v0', 0x60, 'at')
    a.label('koniec')
    a.j(hw.M_BACK); a.nop()
    return a


def patch_elf(elf: bytes, log=lambda *_: None) -> bytes:
    """Wgraj renderer i czcionkę do programu gry. Rozmiar pliku się nie zmienia."""
    import contextlib
    import io
    rend, hw = _load('patch_renderer'), _load('patch_hwfont')
    atlas = ATLAS.read_bytes()
    assert len(atlas) == len(GLYPHS) * hw.GLYPH_BYTES == 96 * 72
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        a, b = Path(t) / 'a', Path(t) / 'b'
        a.write_bytes(elf)
        argv, sys.argv = sys.argv, ['patch_renderer', str(a), str(b)]
        try:
            rend.main()
        finally:
            sys.argv = argv
        data = bytearray(b.read_bytes())
    atlas_va = hw.CAVE + 0x640
    phoff, phnum = struct.unpack_from('<I', data, 28)[0], struct.unpack_from('<H', data, 44)[0]
    seg = [phoff + 32 * k for k in range(phnum)]
    cave = next(o for o in seg if struct.unpack_from('<3I', data, o)[::2] == (1, hw.CAVE))
    foff = struct.unpack_from('<I', data, cave + 4)[0]
    size = 0x640 + len(atlas)
    size += -size % 0x80
    assert foff + size <= len(data) and hw.CAVE + size <= rend.HEAP_BASE
    struct.pack_into('<2I', data, cave + 16, size, size)
    for o in seg:                             # znacznik końca nie może wskazywać wstecz
        t_, off, _, _, fsz = struct.unpack_from('<5I', data, o)
        if fsz == 0 and foff < off < foff + size:
            struct.pack_into('<I', data, o + 4, foff + size)

    def put(va, blob):
        for o in seg:
            t_, off, v, _, fsz = struct.unpack_from('<5I', data, o)
            if t_ == 1 and fsz and v <= va and va + len(blob) <= v + fsz:
                data[off + va - v:off + va - v + len(blob)] = blob
                return
        raise AssertionError(hex(va))

    sadv, fhook, ihook, mhook = hw.CAVE + 0x540, hw.CAVE + 0x5C0, hw.CAVE + 0x600, hw.CAVE + 0x490
    _bh = _bhook(hw, atlas_va)
    flip = (hw.BHOOK + len(_bh.bytes_()) + 7) & ~7
    _fl = _fliphook(hw, flip)
    wrap = flip + len(_fl.bytes_())
    parts = ((hw.BHOOK, _bh, flip), (flip, _fl, wrap),
             (wrap, _wraphook(hw, wrap), mhook), (sadv, _sadv(hw, sadv), fhook),
             (fhook, _fhook(hw, fhook), ihook),
             (ihook, _ihook(hw, ihook), atlas_va), (mhook, _mhook(hw, mhook), hw.CAVE + 0x530))
    for base, asm, limit in parts:
        code = asm.bytes_()
        assert base + len(code) <= limit, hex(base)
        put(base, code)
    jal = lambda op, va: struct.pack('<I', op << 26 | va >> 2 & 0x03FFFFFF)
    put(hw.CAVE + 0x508, bytes(28))             # maska cache stempli _bhook (24 B + magic)
    put(hw.B_S1, jal(3, hw.BHOOK))
    put(hw.B_S2, bytes(4))
    put(hw.F2_SITE, jal(2, fhook))
    put(ITALIC_SITE, jal(2, ihook))
    put(hw.M_SITE, jal(2, mhook))
    put(hw.SADV_SITE, jal(3, sadv))
    put(FLIP_SITE, jal(3, flip))
    put(WRAP_SITE, jal(3, wrap))
    # ADV2 na pen-1 (0x13AAE8) celowo NIEinstalowany od v1.10: halving advance
    # alokatora slotów rozjechał sampling glifów w naszym pipeline
    # (screenshot właściciela: zmasakrowane czcionki w scenach i scrollu).
    # Funkcja _adv2 zostaje jako materiał do ponownej analizy pętli flush.
    # v1.11 zamiast tego: flip strony cache wymuszony na stronę A (FLIP_SITE)
    # i zawijanie piór przy wyczerpaniu cache (WRAP_SITE) — patrz _fliphook.
    for ch in GLYPHS:                         # ASCII -> kod glifu; polskie litery pod znakami RESERVED
        key = RESERVED[PL.index(ch)] if ch in PL else ch
        if key < '\x7f' and (ch in PL or ch not in RESERVED):
            put(hw.TBL + (ord(key) - 0x20) * 2, CODE[ch])
    put(atlas_va, atlas)
    assert len(data) == len(elf)
    log(f'  czcionka: 96 znaków, w tym 18 polskich')
    return bytes(data)
