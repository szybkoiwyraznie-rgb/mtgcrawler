"""Match dump-list entries (lista.txt: <TEX0Hash>-<CLUTHash>-<bits>.png) to
catalog TIM2 entries by CLUT content + format/size. The CLUT is not modified
at runtime, so identical file CLUT bytes => identical runtime CLUT hash.
Uses the dump list's TEX0/CLUT hashes (guaranteed correct) for the texture
pack filenames.
"""
import json, sys, re, os
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from extract_catalog import records_from

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'

PSM_TO_TYPE = {19: 5, 20: 4}  # PSMT8->5, PSMT4->4


def parse_bits(bits_str):
    b = int(bits_str, 16)
    psm = b & 63
    tw = (b >> 6) & 15
    th = (b >> 10) & 15
    return psm, tw, th


def main():
    keys = json.load(open(W + 'keys.json'))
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

    # build CLUT fingerprint for each catalog entry
    print('computing CLUT fingerprints...', flush=True)
    clut_fp = {}
    for c in catalog:
        blob = get_blob(c)
        if blob is None:
            continue
        try:
            info = scan(blob, c['off'])['pics'][0]
        except Exception:
            continue
        raw = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
        fp = xxhash.xxh3_64(raw, seed=0).hexdigest()
        clut_fp[(c['src'], c['rec'], c['off'])] = (fp, info['clut_sz'], info['clut_cnt'])

    # group catalog by (type, w, h, clut_fp)
    from collections import defaultdict
    groups = defaultdict(list)
    for key, (fp, sz, cnt) in clut_fp.items():
        c = next(cc for cc in catalog if (cc['src'], cc['rec'], cc['off']) == key)
        groups[(c['type'], c['w'], c['h'], fp)].append(key)

    # match dump list entries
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
        # find catalog entries with matching type/size, then match CLUT
        cands = [c for c in catalog if c['type'] == typ and c['w'] == w and c['h'] == h]
        if not cands:
            unmatched += 1
            continue
        # match by CLUT fingerprint
        matched_keys = []
        for c in cands:
            key = (c['src'], c['rec'], c['off'])
            if key in clut_fp and clut_fp[key][0] == k['clut']:
                matched_keys.append(key)
        if len(matched_keys) == 1:
            matched += 1
            results.append({'key': k, 'catalog': matched_keys[0]})
        elif len(matched_keys) > 1:
            ambiguous += 1
            results.append({'key': k, 'catalog': matched_keys, 'ambiguous': True})
        else:
            unmatched += 1
    print(f'matched={matched} ambiguous={ambiguous} unmatched={unmatched} '
          f'total={len(keys)}', flush=True)
    json.dump(results, open(W + 'dumplist_match.json', 'w'))


if __name__ == '__main__':
    main()
