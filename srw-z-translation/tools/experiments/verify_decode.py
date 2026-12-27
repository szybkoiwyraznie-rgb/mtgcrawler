"""Verify the indexed TIM2 decoder against PCSX2 dump PNGs (ground truth).

For each dump PNG, try all catalog entries of matching size and score the
decoded image against the dump (exact match or scaled comparison).
"""
import json, sys, glob, os
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
import banlz
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from, pics_in, clut_rgba

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def decode(blob, pc, bits, swz_pal=False, swap_nib=False):
    n = 256 if bits == 8 else 16
    pal = clut_rgba(blob, pc, pc['clut_cnt'])[:n]
    if swz_pal and n >= 24:
        p = pal.copy()
        for base in range(0, n - 24 + 1, 32):
            p[base + 8:base + 16] = pal[base + 16:base + 24]
            p[base + 16:base + 24] = pal[base + 8:base + 16]
        pal = p
    raw = np.frombuffer(blob, dtype=np.uint8, count=pc['img_sz'],
                        offset=pc['img_off'])
    if bits == 8:
        idx = unswizzle8(raw, pc['w'], pc['h'])
    else:
        idx = unswizzle4(raw, pc['w'], pc['h'])
    if swap_nib and bits == 4:
        idx = idx ^ 15
    return pal[idx]


def load_blobs():
    blobs = {}
    for f in sorted(glob.glob(D + '*.bin')):
        if os.path.basename(f) == 'twp.bin':
            continue
        blobs[os.path.basename(f)] = open(f, 'rb').read()
    blobs['twp.bin'] = open(D + 'twp.bin', 'rb').read()
    return blobs


def main():
    catalog = json.load(open(W + 'catalog.json'))
    blobs = load_blobs()
    # pre-decode all twp.bin records once
    print('pre-decoding twp.bin records...', flush=True)
    twp_blobs = {}
    for k, b in records_from(blobs['twp.bin']):
        twp_blobs[k] = b
    print(f'twp records: {len(twp_blobs)}', flush=True)

    # load dumps
    dumps = []
    for p in sorted(glob.glob(W + '*.png')):
        if 'catalog' in p:
            continue
        im = Image.open(p).convert('RGBA')
        arr = np.array(im)
        # guess native size: nearest catalog size that divides the dump
        for s in (4, 2):
            sw, sh = arr.shape[1] // s, arr.shape[0] // s
            if any(c['w'] == sw and c['h'] == sh for c in catalog):
                im2 = im.resize((sw, sh), Image.NEAREST)
                dumps.append((os.path.basename(p) + f'(x{s})', np.array(im2)))
        dumps.append((os.path.basename(p), arr))

    # for each dump, find candidates by size
    best = {}
    import sys
    maxd = int(os.environ.get('MAX_DUMPS', '0'))
    for name, arr in dumps:
        if maxd and len(best) >= maxd:
            break
        print('dump', name, flush=True)
        dw, dh = arr.shape[1], arr.shape[0]
        cands = [c for c in catalog if (c['w'], c['h']) == (dw, dh)]
        if not cands:
            print(f'{name}: {dw}x{dh} NO candidates')
            continue
        # palette pre-filter: dump's unique colors must be (approx) palette entries
        flat = arr.reshape(-1, 4)
        dcolors = np.unique(flat, axis=0)
        dpack = (dcolors[:, 0].astype(np.int64) * 256 + dcolors[:, 1]) * 256 + dcolors[:, 2]
        bestscore = (-1, None)
        scored = []
        for c in cands:
            if c['src'] == 'twp.bin':
                blob = twp_blobs.get(c['rec'])
                if blob is None:
                    continue
            else:
                blob = blobs[c['src']]
            info = scan(blob, c['off'])['pics'][0]
            bits = 8 if c['type'] == 5 else 4
            n = 256 if bits == 8 else 16
            pal = clut_rgba(blob, info, info['clut_cnt'])[:n]
            pack = (pal[:, 0].astype(np.int64) * 256 + pal[:, 1]) * 256 + pal[:, 2]
            cov = np.mean(np.isin(dpack, pack))
            scored.append((cov, c, blob))
        # keep top candidates by palette coverage, but also any with exact full coverage
        keep = [s for s in scored if s[0] >= 0.6]
        if not keep:
            keep = sorted(scored, key=lambda s: -s[0])[:5]
        print(f'  cands={len(cands)} keep={len(keep)} bestcov={keep[0][0]:.2f}', flush=True)
        bestscore = (-1, None)
        for cov, c, blob in keep:
            info = scan(blob, c['off'])['pics'][0]
            bits = 8 if c['type'] == 5 else 4
            for swz_pal, swap_nib in [(False, False), (True, False), (False, True), (True, True)]:
                img = decode(blob, info, bits, swz_pal, swap_nib)
                diff = np.abs(img.astype(int) - arr.astype(int)).mean()
                if diff > bestscore[0]:
                    bestscore = (diff, (c, swz_pal, swap_nib))
            for swz_pal, swap_nib in [(False, False), (True, False), (False, True), (True, True)]:
                img = decode(blob, info, bits, swz_pal, swap_nib)
                diff = np.abs(img.astype(int) - arr.astype(int)).mean()
                if diff > bestscore[0]:
                    bestscore = (diff, (c, swz_pal, swap_nib))
        if bestscore[1]:
            c, swz_pal, swap_nib = bestscore[1]
            print(f'{name}: {dw}x{dh} best meandiff={bestscore[0]:.2f} '
                  f'src={c["src"]} rec={c["rec"]} off={c["off"]} swz={swz_pal} nib={swap_nib}')
            best[name] = (c, swz_pal, swap_nib, bestscore[0])
        else:
            print(f'{name}: no decode')
    json.dump({k: (v[0], v[1], v[2]) for k, v in best.items()},
              open(W + 'verify_best.json', 'w'), default=str)


if __name__ == '__main__':
    main()
