"""Build a file-CLUT-bytes -> GS-CLUT-hash mapping from the dump PNGs, then
match all dump-list entries to catalog textures by CLUT content + format.

The GS CLUT hash is over the GS-memory u16 CLUT array (read as u32). The
file CLUT bytes (u16 ABGR1555) determine the GS CLUT memory via the game's
DMA. Dump PNGs give both: the GS CLUT hash (filename) and the file CLUT
bytes (via the matched catalog entry). We learn the mapping, then match
remaining dump-list entries by their GS CLUT hash.
"""
import json, sys, os, re
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from
from verify_exhaustive import clut_rgba

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
PSM_TO_TYPE = {19: 5, 20: 4}


def parse_bits(bits_str):
    b = int(bits_str, 16)
    return b & 63, (b >> 6) & 15, (b >> 10) & 15


def main():
    catalog = json.load(open(W + 'catalog.json'))
    keys = json.load(open(W + 'keys.json'))
    ve = json.load(open(W + 'verify_exhaustive.json'))
    blobs = {f: open(D + f, 'rb').read() for f in
             ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin')}
    twp_blobs = {}
    for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
        twp_blobs[k] = b

    def get_blob(c):
        if c['src'] == 'twp.bin':
            return twp_blobs.get(c['rec'])
        return blobs.get(c['src'])

    # catalog lookup by (src, rec, off)
    cat_by_key = {(c['src'], c['rec'], c['off']): c for c in catalog}

    # Step 1: build file-CLUT -> GS-CLUT-hash from dump PNGs with good matches
    clut_map = {}  # file clut bytes -> gs clut hash
    tex0_map = {}  # (src,rec,off) -> tex0 hash (from dump filename)
    print('building CLUT map from dumps...', flush=True)
    for name, top in ve.items():
        if not top or top[0][0] < 0.5:
            continue
        rate, src, rec, off, typ = top[0]
        # parse filename hashes
        m = re.match(r'([0-9a-f]+)-([0-9a-f]+)-([0-9a-f]+)\.png', name)
        if not m:
            continue
        tex0_h, clut_h, bits = m.groups()
        c = cat_by_key.get((src, rec, off))
        if c is None:
            continue
        blob = get_blob(c)
        if blob is None:
            continue
        info = scan(blob, c['off'])['pics'][0]
        clut_raw = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
        clut_map[clut_raw] = clut_h
        tex0_map[(src, rec, off)] = tex0_h
    print(f'CLUT map entries: {len(clut_map)}', flush=True)

    # reverse: gs clut hash -> file clut bytes
    gs_to_file = {v: k for k, v in clut_map.items()}

    # Step 2: for each dump-list entry, match by CLUT hash -> file CLUT bytes
    matched = 0
    ambiguous = 0
    unmatched = 0
    results = []
    for k in keys:
        psm, tw, th = parse_bits(k['bits'])
        typ = PSM_TO_TYPE.get(psm)
        if typ is None:
            unmatched += 1
            continue
        w, h = 1 << tw, 1 << th
        file_clut = gs_to_file.get(k['clut'])
        if file_clut is None:
            unmatched += 1
            continue
        # find catalog entries with matching CLUT bytes + type/size
        cands = []
        for c in catalog:
            if c['type'] != typ or c['w'] != w or c['h'] != h:
                continue
            blob = get_blob(c)
            if blob is None:
                continue
            try:
                info = scan(blob, c['off'])['pics'][0]
            except Exception:
                continue
            if blob[info['clut_off']:info['clut_off'] + info['clut_sz']] == file_clut:
                cands.append((c['src'], c['rec'], c['off']))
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


if __name__ == '__main__':
    main()
