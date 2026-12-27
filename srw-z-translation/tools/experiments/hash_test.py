"""Test: does PCSX2 TEX0Hash (XXH3 over GS block data) match a known dump name?

Known targets (from dump file names: TEX0Hash-CLUTHash-bits):
  portrait  fe99b6ef2b13d416-a449ad5805b3bb2-00006653  (512x512 PSMT8)
  atlas     1ac866a6f07aa832-f19592c3c61ef60f-00006253  (512x256 PSMT8)
"""
import sys, os
import numpy as np
import xxhash
sys.path.insert(0, os.path.dirname(__file__))
from tim2_scan import scan
from variants import DATA
from gsdec import BLK8
from variants import swizzle_perm

TARGET_TEX0 = {
    0xfe99b6ef2b13d416: ('portrait', 512, 512),
    0x1ac866a6f07aa832: ('atlas', 512, 256),
}
TARGET_CLUT = {0x0a449ad5805b3bb2: 'portrait', 0xf19592c3c61ef60f: 'atlas'}


def block_stream(raw, w, h, ppr):
    """Raw GS image bytes -> concatenated 256-byte blocks in raster block order."""
    out = []
    for by in range(h // 16):
        for bx in range(w // 16):
            page = (by // 4) * ppr + (bx // 8)
            blk = BLK8[by % 4, bx % 8]
            off = page * 8192 + blk * 256
            out.append(raw[off:off + 256])
    return b''.join(out)


def main():
    hits = []
    n_tested = 0
    for fname in sorted(os.listdir(DATA)):
        data = open(os.path.join(DATA, fname), 'rb').read()
        starts = []
        i = data.find(b'TIM2')
        while i != -1:
            starts.append(i)
            i = data.find(b'TIM2', i + 1)
        for s in starts:
            try:
                info = scan(data, s)
            except Exception:
                continue
            for pc in info['pics']:
                if pc['img_type'] != 5:
                    continue
                w, h = pc['w'], pc['h']
                if w % 16 or h % 16:
                    continue
                raw = np.frombuffer(data, dtype=np.uint8, count=pc['img_sz'], offset=pc['img_off'])
                raw = raw.tobytes()
                for ppr in range(1, 9):
                    if (h // 16 + 3) // 4 * ppr * 8192 > len(raw) + 8192 * ppr:
                        pass
                    try:
                        stream = block_stream(raw, w, h, ppr)
                    except Exception:
                        continue
                    hv = xxhash.xxh3_64_intdigest(stream)
                    n_tested += 1
                    if hv in TARGET_TEX0:
                        hits.append(('TEX0', TARGET_TEX0[hv][0], fname, s, pc['off'], w, h, 'ppr', ppr))
                    # CLUT hash candidates for this picture
                    if pc['clut_cnt'] >= 256:
                        clut = data[pc['clut_off']:pc['clut_off'] + 1024]
                        cands = {'raw': clut}
                        arr = np.frombuffer(clut, dtype='<u4').copy()
                        cands['swz'] = arr[swizzle_perm(256)].astype('<u4').tobytes()
                        for tag, cb in cands.items():
                            ch = xxhash.xxh3_64_intdigest(cb)
                            if ch in TARGET_CLUT:
                                hits.append(('CLUT', TARGET_CLUT[ch], tag, fname, s, pc['off']))
    print('tested', n_tested)
    if not hits:
        print('NO HITS')
    for hline in hits:
        print(hline)


if __name__ == '__main__':
    main()
