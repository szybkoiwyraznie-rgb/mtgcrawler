"""Diagnose index-map mapping: given a dump whose palette matches a TIM2
picture exactly, map dump pixels -> palette indices, then compare against
decoded index maps under many swizzle/nibble variants. Reports exact-match
rate per variant.
"""
import json, sys, glob, os
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
import banlz
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from verify_decode import records_from, clut_rgba, decode

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def variants(blob, pc, bits):
    w, h = pc['w'], pc['h']
    raw = np.frombuffer(blob, dtype=np.uint8, count=pc['img_sz'],
                        offset=pc['img_off'])
    out = {}
    # 8-bit
    if bits == 8:
        out['unswizzle8'] = unswizzle8(raw, w, h)
        out['linear'] = raw.reshape(h, w)
        # 128x64 page swap variants
        a = raw.reshape(h // 64, 64, 128, w // 128, 128)
        out['pages_swap'] = a.swapaxes(2, 3).reshape(-1)[:w * h]
    # 4-bit
    else:
        nib = np.frombuffer(raw, dtype=np.uint8)
        hi = (nib >> 4) & 0xF
        lo = nib & 0xF
        out['unswizzle4'] = unswizzle4(raw, w, h)
        out['unswizzle4_hifirst'] = unswizzle4(raw, w, h) ^ 15
        # linear, high nibble first
        lin = np.empty(w * h, dtype=np.uint8)
        lin[0::2] = hi
        lin[1::2] = lo
        out['linear_hi_first'] = lin.reshape(h, w)
        lin2 = np.empty(w * h, dtype=np.uint8)
        lin2[0::2] = lo
        lin2[1::2] = hi
        out['linear_lo_first'] = lin2.reshape(h, w)
        # also try byte-swapped: even bytes = pixel pairs (p1,p0)
        out['linear_byteswap'] = lin2.reshape(h, w)
    return out


def main():
    catalog = json.load(open(W + 'catalog.json'))
    blobs = {f: open(D + f, 'rb').read() for f in
             ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin')}
    dumps = [p for p in glob.glob(W + '*.png') if 'catalog' not in p]
    for dp in dumps:
        name = os.path.basename(dp)
        im = Image.open(dp).convert('RGBA')
        arr = np.array(im)
        dw, dh = arr.shape[1], arr.shape[0]
        cands = [c for c in catalog if (c['w'], c['h']) == (dw, dh)]
        found = None
        for c in cands:
            if c['src'] not in blobs:
                continue
            blob = blobs[c['src']]
            info = scan(blob, c['off'])['pics'][0]
            bits = 8 if c['type'] == 5 else 4
            n = 256 if bits == 8 else 16
            pal = clut_rgba(blob, info, info['clut_cnt'])[:n]
            flat = arr.reshape(-1, 4)
            dcolors = np.unique(flat, axis=0)
            dpack = dcolors[:, 0].astype(np.int64) * 65536 + dcolors[:, 1].astype(np.int64) * 256 + dcolors[:, 2]
            pack = pal[:, 0].astype(np.int64) * 65536 + pal[:, 1].astype(np.int64) * 256 + pal[:, 2]
            if np.all(np.isin(dpack, pack)):
                found = (c, blob, info, pal, bits)
                break
        if not found:
            print(f'{name}: no exact-palette candidate', flush=True)
            continue
        c, blob, info, pal, bits = found
        print(f'{name}: exact palette, src={c["src"]} off={c["off"]} type={c["type"]}', flush=True)
        # map dump -> indices via sorted palette
        dpack_full = arr[:, :, 0].astype(np.int64) * 65536 + arr[:, :, 1].astype(np.int64) * 256 + arr[:, :, 2]
        pal_i = pal.astype(np.int64)
        pack_arr = pal_i[:, 0] * 65536 + pal_i[:, 1] * 256 + pal_i[:, 2]
        s = np.argsort(pack_arr)
        ps = pack_arr[s]
        pos = np.searchsorted(ps, dpack_full.ravel())
        didx = s[np.clip(pos, 0, len(s) - 1)].reshape(dh, dw).astype(np.int64)
        for vn, idx in variants(blob, info, bits).items():
            exact = np.mean(idx.astype(np.int64) == didx)
            print(f'    {vn}: exact={exact:.3f}', flush=True)


if __name__ == '__main__':
    main()
