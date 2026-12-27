"""Exhaustive index-map verification: for each dump PNG, decode EVERY catalog
candidate whose palette exactly covers the dump's colors, compute the
index-map exact-match rate, and report the best.
"""
import json, sys, glob, os
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
import banlz
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def clut_rgba(blob, pc, n):
    if pc['clut_type'] == 3:
        raw = np.frombuffer(blob, dtype=np.uint8, count=n * 4,
                            offset=pc['clut_off']).reshape(n, 4).astype(np.int32)
        r, g, b, a = raw[:, 0], raw[:, 1], raw[:, 2], raw[:, 3]
        a = np.minimum(a * 2, 255)
    else:
        raw = np.frombuffer(blob, dtype='<u2', count=n,
                            offset=pc['clut_off']).astype(np.int32)
        r = (raw & 0x1F) << 3
        g = ((raw >> 5) & 0x1F) << 3
        b = ((raw >> 10) & 0x1F) << 3
        a = np.where(raw >> 15, 255, 0)
    return np.stack([r, g, b, a], axis=1).astype(np.uint8)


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

    results = {}
    for dp in sorted(glob.glob(W + '*.png')):
        name = os.path.basename(dp)
        arr = np.array(Image.open(dp).convert('RGBA'))
        dh, dw = arr.shape[:2]
        cands = [c for c in catalog if (c['w'], c['h']) == (dw, dh)]
        dpack = arr[:, :, 0].astype(np.int64) * 65536 + arr[:, :, 1].astype(np.int64) * 256 + arr[:, :, 2]
        dcolors = np.unique(arr.reshape(-1, 4), axis=0)
        dpack_u = dcolors[:, 0].astype(np.int64) * 65536 + dcolors[:, 1].astype(np.int64) * 256 + dcolors[:, 2]
        scored = []
        for c in cands:
            blob = get_blob(c)
            if blob is None:
                continue
            info = scan(blob, c['off'])['pics'][0]
            bits = 8 if c['type'] == 5 else 4
            n = 256 if bits == 8 else 16
            try:
                pal = clut_rgba(blob, info, info['clut_cnt'])[:n]
            except Exception:
                continue
            pack = pal[:, 0].astype(np.int64) * 65536 + pal[:, 1].astype(np.int64) * 256 + pal[:, 2]
            if not np.all(np.isin(dpack_u, pack)):
                continue
            # index map of dump
            s = np.argsort(pack)
            didx = s[np.clip(np.searchsorted(pack[s], dpack.ravel()), 0, len(s) - 1)].reshape(dh, dw)
            raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
            if bits == 8:
                idx = unswizzle8(raw, dw, dh)
            else:
                idx = unswizzle4(raw, dw, dh)
            rate = (idx.astype(np.int64) == didx).mean()
            scored.append((rate, c['src'], c['rec'], c['off'], c['type']))
        scored.sort(reverse=True)
        results[name] = scored[:5]
        top = scored[0] if scored else None
        print(f'{name}: {len(cands)} cands, {len(scored)} palette-exact',
              f'best exact={top[0]:.3f} src={top[1]} rec={top[2]} off={top[3]} type={top[4]}'
              if top else 'NO MATCH', flush=True)
    json.dump({k: [list(x) for x in v] for k, v in results.items()},
              open(W + 'verify_exhaustive.json', 'w'))


if __name__ == '__main__':
    main()
