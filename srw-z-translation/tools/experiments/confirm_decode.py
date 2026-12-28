"""Confirm decoded RGBA matches dump PNGs for the top matches from
verify_exhaustive.json. Reports per-image mean diff and exact-color fraction.
"""
import json, sys, glob, os
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from verify_exhaustive import clut_rgba
from extract_catalog import records_from

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def main():
    catalog = json.load(open(W + 'catalog.json'))
    blobs = {f: open(D + f, 'rb').read() for f in
             ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin')}
    twp_blobs = {}
    for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
        twp_blobs[k] = b

    def get_blob(c):
        if c['src'] == 'twp.bin':
            return twp_blobs.get(c['rec'])
        return blobs.get(c['src'])

    res = json.load(open(W + 'verify_exhaustive.json'))
    for name, top in res.items():
        if not top or top[0][0] < 0.5:
            continue
        rate, src, rec, off, typ = top[0]
        arr = np.array(Image.open(W + name).convert('RGBA'))
        dh, dw = arr.shape[:2]
        c = next(cc for cc in catalog if cc['src'] == src and cc['off'] == off
                 and cc['w'] == dw and cc['h'] == dh)
        blob = get_blob(c)
        info = scan(blob, c['off'])['pics'][0]
        n = 256 if typ == 5 else 16
        pal = clut_rgba(blob, info, info['clut_cnt'])[:n]
        raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
        idx = unswizzle8(raw, dw, dh) if typ == 5 else unswizzle4(raw, dw, dh)
        img = pal[idx]
        diff = np.abs(img.astype(int) - arr.astype(int)).mean()
        eq = (img == arr).all(axis=2).mean()
        print(f'{name}: idx_exact={rate:.3f} rgb_meandiff={diff:.1f} color_exact={eq:.3f} '
              f'src={src} off={off} type={typ}', flush=True)


if __name__ == '__main__':
    main()
