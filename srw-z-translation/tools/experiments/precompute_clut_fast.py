"""Fast precompute of CLUT byte hashes for all catalog entries.
Pre-scans each blob once, caches all TIM2 blocks.
"""
import json, sys, os
import xxhash
from collections import defaultdict

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from extract_catalog import records_from

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
W = '/home/user/mtgcrawler/srw-z-translation/local/work/'

# Load blobs
blobs = {}
for f in ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin'):
    blobs[f] = open(D + f, 'rb').read()
    print(f'Loaded {f}: {len(blobs[f])} bytes', flush=True)

twp_blobs = {}
for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
    twp_blobs[k] = b
print(f'Loaded twp.bin: {len(twp_blobs)} records', flush=True)

def get_blob(src, rec):
    if src == 'twp.bin':
        return twp_blobs.get(rec)
    return blobs.get(src)

catalog = json.load(open(W + 'catalog.json'))

# Pre-scan each blob: find all TIM2 blocks and their CLUT info
# Group catalog entries by (src, rec) to avoid re-scanning
by_blob = defaultdict(list)
for c in catalog:
    by_blob[(c['src'], c['rec'])].append(c)

result = []
for (src, rec), cats in by_blob.items():
    blob = get_blob(src, rec)
    if blob is None:
        for c in cats:
            result.append({**c, 'clut_hash': None, 'clut_cnt': None, 'clut_sz': None})
        continue
    # Scan all TIM2 blocks in this blob
    offsets = sorted(set(c['off'] for c in cats))
    # Cache scan results by offset
    scan_cache = {}
    for off in offsets:
        try:
            info = scan(blob, off)['pics'][0]
            scan_cache[off] = info
        except Exception:
            scan_cache[off] = None

    for c in cats:
        info = scan_cache.get(c['off'])
        if info is None:
            result.append({**c, 'clut_hash': None, 'clut_cnt': None, 'clut_sz': None})
            continue
        clut_bytes = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
        chash = xxhash.xxh3_64(clut_bytes, seed=0).hexdigest()
        result.append({**c, 'clut_hash': chash, 'clut_cnt': info['clut_cnt'],
                       'clut_sz': info['clut_sz']})
    print(f'  {src} rec={rec}: {len(cats)} entries', flush=True)

json.dump(result, open(W + 'catalog_clut.json', 'w'))
print(f'Done: {len(result)} entries with CLUT hashes')
