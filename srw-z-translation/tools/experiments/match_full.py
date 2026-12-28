"""Comprehensive dump-list matching:
1. For each dump PNG, find the best-matching catalog texture by pixel content
   (index-map exact match), handling downscaled dumps.
2. Build file-CLUT-bytes -> GS-CLUT-hash mapping from these matches.
3. Match all dump-list entries by GS CLUT hash -> file CLUT bytes -> catalog.
"""
import json, sys, os, re, glob
import numpy as np
from PIL import Image
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def parse_bits(bits_str):
    b = int(bits_str, 16)
    return b & 63, (b >> 6) & 15, (b >> 10) & 15


def main():
    catalog = json.load(open(W + 'catalog.json'))
    keys = json.load(open(W + 'keys.json'))
    blobs = {f: open(D + f, 'rb').read() for f in
             ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin')}
    twp_blobs = {}
    for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
        twp_blobs[k] = b

    def get_blob(c):
        if c['src'] == 'twp.bin':
            return twp_blobs.get(c['rec'])
        return blobs.get(c['src'])

    cat_by_key = {(c['src'], c['rec'], c['off']): c for c in catalog}

    # precompute CLUT bytes for each catalog entry
    print('precomputing catalog CLUT bytes...', flush=True)
    clut_bytes = {}
    for c in catalog:
        blob = get_blob(c)
        if blob is None:
            continue
        try:
            info = scan(blob, c['off'])['pics'][0]
        except Exception:
            continue
        clut_bytes[(c['src'], c['rec'], c['off'])] = \
            blob[info['clut_off']:info['clut_off'] + info['clut_sz']]

    # Step 1: match dump PNGs to catalog by pixel content
    clut_map = {}  # file clut bytes -> gs clut hash
    tex0_from_dump = {}  # (src,rec,off) -> tex0 hash
    print('matching dump PNGs...', flush=True)
    for dp in sorted(glob.glob(W + '*.png')):
        name = os.path.basename(dp)
        m = re.match(r'([0-9a-f]+)-([0-9a-f]+)-([0-9a-f]+)\.png', name)
        if not m:
            continue
        tex0_h, clut_h, bits = m.groups()
        psm, tw, th = parse_bits(bits)
        w, h = 1 << tw, 1 << th
        arr = np.array(Image.open(dp).convert('RGBA'))
        # if dump is larger than catalog max, downscale
        if arr.shape[1] > w or arr.shape[0] > h:
            arr = np.array(Image.open(dp).convert('RGBA').resize((w, h), Image.NEAREST))
        dpack = arr[:, :, 0].astype(np.int64) * 65536 + arr[:, :, 1].astype(np.int64) * 256 + arr[:, :, 2]
        dcolors = np.unique(arr.reshape(-1, 4), axis=0)
        dpack_u = dcolors[:, 0].astype(np.int64) * 65536 + dcolors[:, 1].astype(np.int64) * 256 + dcolors[:, 2]
        # find catalog candidates by size
        cands = [c for c in catalog if c['w'] == w and c['h'] == h]
        best = None
        best_rate = 0
        for c in cands:
            key = (c['src'], c['rec'], c['off'])
            if key not in clut_bytes:
                continue
            blob = get_blob(c)
            if blob is None:
                continue
            info = scan(blob, c['off'])['pics'][0]
            n = 256 if c['type'] == 5 else 16
            # palette check
            pal = clut_rgba_bytes(blob, info, n)
            pack = pal[:, 0].astype(np.int64) * 65536 + pal[:, 1].astype(np.int64) * 256 + pal[:, 2]
            if not np.all(np.isin(dpack_u, pack)):
                continue
            # index map
            s = np.argsort(pack)
            didx = s[np.clip(np.searchsorted(pack[s], dpack.ravel()), 0, len(s) - 1)].reshape(h, w)
            raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
            idx = unswizzle8(raw, w, h) if c['type'] == 5 else unswizzle4(raw, w, h)
            rate = (idx.astype(np.int64) == didx).mean()
            if rate > best_rate:
                best_rate = rate
                best = key
        if best is not None and best_rate >= 0.3:
            clut_map[clut_bytes[best]] = clut_h
            tex0_from_dump[best] = tex0_h
            print(f'  {name}: matched {best} rate={best_rate:.3f}', flush=True)
    print(f'CLUT map entries: {len(clut_map)}', flush=True)

    # Step 2: match dump-list entries
    gs_to_file = {v: k for k, v in clut_map.items()}
    matched = 0
    ambiguous = 0
    unmatched = 0
    results = []
    for k in keys:
        file_clut = gs_to_file.get(k['clut'])
        if file_clut is None:
            unmatched += 1
            continue
        psm, tw, th = parse_bits(k['bits'])
        w, h = 1 << tw, 1 << th
        cands = []
        for c in catalog:
            if c['w'] != w or c['h'] != h:
                continue
            key = (c['src'], c['rec'], c['off'])
            if clut_bytes.get(key) == file_clut:
                cands.append(key)
        if len(cands) == 1:
            matched += 1
            results.append({'key': k, 'catalog': cands[0],
                            'tex0': k['tex0'], 'clut': k['clut'], 'bits': k['bits']})
        elif len(cands) > 1:
            ambiguous += 1
            results.append({'key': k, 'catalog': cands, 'ambiguous': True,
                            'tex0': k['tex0'], 'clut': k['clut'], 'bits': k['bits']})
        else:
            unmatched += 1
    print(f'matched={matched} ambiguous={ambiguous} unmatched={unmatched} '
          f'total={len(keys)}', flush=True)
    json.dump(results, open(W + 'dumplist_match.json', 'w'))


def clut_rgba_bytes(blob, info, n):
    from verify_exhaustive import clut_rgba
    return clut_rgba(blob, info, info['clut_cnt'])[:n]


if __name__ == '__main__':
    main()
