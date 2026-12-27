"""Match catalog TIM2 entries to keys.json by the clean TEX0 hash
(XXH3-64 over the raw image bytes = GS memory layout). Reports match rate
and validates the hash approach for unmodified textures.
"""
import json, sys, os
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from extract_catalog import records_from

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def main():
    keys = json.load(open(W + 'keys.json'))
    tex0_set = {k['tex0'] for k in keys}
    print('keys:', len(keys), 'unique tex0:', len(tex0_set))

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

    matched = 0
    total = 0
    matched_keys = set()
    for c in catalog:
        blob = get_blob(c)
        if blob is None:
            continue
        try:
            info = scan(blob, c['off'])['pics'][0]
        except Exception:
            continue
        raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'],
                            offset=info['img_off'])
        h = xxhash.xxh3_64(raw.tobytes(), seed=0).hexdigest()
        total += 1
        if h in tex0_set:
            matched += 1
            matched_keys.add(h)
        if total % 1000 == 0:
            print(f'  {total} processed, {matched} matched', flush=True)
    print(f'DONE: {matched}/{total} catalog entries matched a key TEX0 hash '
          f'({100*matched/total:.1f}%)')
    print(f'unique matched keys: {len(matched_keys)}')


if __name__ == '__main__':
    main()
