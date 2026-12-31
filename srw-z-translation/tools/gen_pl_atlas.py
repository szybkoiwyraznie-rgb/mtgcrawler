#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atlas połówkowy SRW Z (PL): 96 glifów, 12×24, 2 bpp, 72 B/znak.

Wcześniejsza wersja (DejaVu Sans, em 18, ściskanie bbox do 10×21) gniotła
szerokie litery (m, W, M) i zostawiała tusz w kolumnie 1, którą blit gry
zjada. Teraz: DejaVu Sans Mono w naturalnym kroju 16 px, bez ściskania,
kolumna 0 pusta (margines na filtr krawędzi), tusz w 2..11.

  python tools/gen_pl_atlas.py --out tools/srwz_atlas_pl

Potrzebuje Pillow. Wynik ``srwz_atlas_pl.bin`` jest w repo — patcher nie
renderuje czcionki.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT_DEFAULT = HERE.parent / 'assets' / 'fonts' / 'DejaVuSansMono.ttf'

CW, CH = 12, 24
K = 4
HW_BASE = 0x8540
MIN_LEFT = 2          # kolumny 0..1 puste: blit zjada/wygasza lewą krawędź

PUNCT = ['.', '"', "'", '!', ',', '-', '?']
PL = list('ĄĆĘŁŃÓŚŹŻąćęłńóśźż')
RESERVED = ['@', '#', '&', '*', '+', '<', '=', '>', '[', '\\', ']',
            '^', '_', '`', '{', '|', '}', '~']
EXTRA = list('…():%+/=;')


def chars(extra=True):
    base = (PUNCT
            + [chr(c) for c in range(ord('0'), ord('9') + 1)]
            + [chr(c) for c in range(ord('A'), ord('Z') + 1)]
            + [chr(c) for c in range(ord('a'), ord('z') + 1)]
            + PL)
    return base + EXTRA if extra else base


def render_glyph(font, ch, baseline):
    if ch == '…':
        lv = [[3 if baseline - 3 <= y < baseline and x in (2, 3, 6, 7, 9, 10) else 0
               for x in range(CW)] for y in range(CH)]
        return lv, [(x, y) for y in range(CH) for x in range(CW) if lv[y][x]]

    ascent, _ = font.getmetrics()
    big = Image.new('L', (64 * K, CH * K), 0)
    d = ImageDraw.Draw(big)
    bb = d.textbbox((0, 0), ch, font=font)
    d.text((4 * K - bb[0], baseline * K - ascent), ch, font=font, fill=255)
    cell = big.resize((64, CH), Image.LANCZOS)
    px = cell.load()
    src = []
    for y in range(CH):
        row = []
        for x in range(64):
            a = px[x, y]
            row.append(3 if a >= 170 else 2 if a >= 100 else 1 if a >= 40 else 0)
        src.append(row)
    ink = [(x, y) for y in range(CH) for x in range(64) if src[y][x]]
    lv = [[0] * CW for _ in range(CH)]
    if ink:
        xs = [p[0] for p in ink]
        left, right = min(xs), max(xs)
        w = right - left + 1
        maxw = CW - MIN_LEFT
        if w > maxw:
            crop = Image.new('L', (w, CH), 0)
            cp = crop.load()
            for y in range(CH):
                for x in range(w):
                    cp[x, y] = src[y][left + x] * 85
            crop = crop.resize((maxw, CH), Image.LANCZOS)
            cp = crop.load()
            for y in range(CH):
                for x in range(maxw):
                    a = cp[x, y]
                    lv[y][MIN_LEFT + x] = (3 if a >= 170 else 2 if a >= 100
                                           else 1 if a >= 40 else 0)
        else:
            dx = max(MIN_LEFT, (CW - w) // 2)
            if dx + w > CW:
                dx = CW - w
            dx = max(dx, MIN_LEFT)
            for y in range(CH):
                for x in range(w):
                    nx = dx + x
                    if nx < CW:
                        lv[y][nx] = src[y][left + x]
    for x in range(CW):
        lv[0][x] = 0
    for y in range(CH):
        lv[y][0] = 0
    ink = [(x, y) for y in range(CH) for x in range(CW) if lv[y][x]]
    return lv, ink


def pack(lv):
    out = bytearray()
    for y in range(CH):
        w = 0
        for x in range(CW):
            w |= (lv[y][x] & 3) << (22 - 2 * x)
        out += bytes([(w >> 16) & 0xFF, (w >> 8) & 0xFF, w & 0xFF])
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', default=str(FONT_DEFAULT))
    ap.add_argument('--size', type=int, default=16)
    ap.add_argument('--baseline', type=int, default=19)
    ap.add_argument('--out', required=True, help='prefiks wyjścia (bez rozszerzenia)')
    ap.add_argument('--extra', action='store_true', default=True)
    ap.add_argument('--no-extra', action='store_false', dest='extra')
    a = ap.parse_args()

    font = ImageFont.truetype(a.font, a.size * K)
    cs = chars(a.extra)
    assert len(cs) == (96 if a.extra else 87) and len(RESERVED) == len(PL) == 18

    data = bytearray()
    glyphs = []
    for i, ch in enumerate(cs):
        lv, ink = render_glyph(font, ch, a.baseline)
        data += pack(lv)
        glyphs.append(lv)
        if ch in PL:
            ys = [p[1] for p in ink] or [a.baseline]
            print('PL %s idx=%d ink rows %d..%d (baseline %d)' %
                  (ch, i, min(ys), max(ys), a.baseline))

    Path(a.out + '.bin').write_bytes(bytes(data))
    Path(a.out + '69.bin').write_bytes(bytes(data[:69 * 72]))

    cols, scale, gap = 29, 6, 2
    rows = (len(cs) + cols - 1) // cols
    sheet = Image.new('L', (cols * (CW * scale + gap) + gap,
                            rows * (CH * scale + gap) + gap), 64)
    for i, lv in enumerate(glyphs):
        cell = Image.new('L', (CW, CH), 0)
        cp = cell.load()
        for y in range(CH):
            for x in range(CW):
                cp[x, y] = lv[y][x] * 85
        sheet.paste(cell.resize((CW * scale, CH * scale), Image.NEAREST),
                    (gap + (i % cols) * (CW * scale + gap),
                     gap + (i // cols) * (CH * scale + gap)))
    sheet.save(a.out + '.png')

    assign = {
        'note': 'SRW Z PL half-width font. Regular = 0x8540+index, bold = +96. '
                'DejaVu Sans Mono 16 px, no bbox squeeze, left column empty.',
        'font': str(Path(a.font).name), 'em_size': a.size, 'baseline_row': a.baseline,
        'cell': [CW, CH], 'glyphs': [],
    }
    for i, ch in enumerate(cs):
        g = {'index': i, 'char': ch, 'code': HW_BASE + i,
             'bold_code': HW_BASE + len(cs) + i, 'dialogue_byte': None}
        if ch in PL:
            g['dialogue_byte'] = RESERVED[PL.index(ch)]
        assign['glyphs'].append(g)
    Path(a.out + '.json').write_text(json.dumps(assign, ensure_ascii=False, indent=1),
                                     encoding='utf-8')

    print('atlas: %d glyphs, %d bytes -> %s.bin (+69 baseline, png, json)'
          % (len(cs), len(data), a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
