"""Match ISO TIM2 PSMT8 textures against Korean key list (TEX0 / CLUT XXH3 hashes)."""
import sys, os, json, collections
import numpy as np
import xxhash
sys.path.insert(0, os.path.dirname(__file__))
from tim2_scan import scan
from gsdec import BLK8
from variants import swizzle_perm

DATA = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data'
KEYS = '/home/user/mtgcrawler/srw-z-translation/local/work/keys.json'
keys = json.load(open(KEYS))
TEX0 = {}
CLUT = collections.defaultdict(list)
for r in keys:
    TEX0.setdefault(int(r['tex0'], 16), []).append(r)
    CLUT[int(r['clut'], 16)].append(r['name'])
print('key tex0', len(TEX0), 'key clut', len(CLUT))


def block_stream(raw, w, h, ppr):
    out = []
    for by in range(h // 16):
        for bx in range(w // 16):
            page = (by // 4) * ppr + (bx // 8)
            blk = BLK8[by % 4, bx % 8]
            off = page * 8192 + blk * 256
            out.append(raw[off:off + 256])
    return b''.join(out)


def main():
    hits_tex = []
    hits_clut = []
    tested = 0
    per_file = collections.Counter()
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
                if w % 16 or h % 16 or (w, h) not in ((512, 256), (512, 512), (256, 256), (1024, 512)):
                    continue
                per_file[fname] += 1
                raw = np.frombuffer(data, dtype=np.uint8, count=pc['img_sz'], offset=pc['img_off']).tobytes()
                for ppr in range(1, 9):
                    stream = block_stream(raw, w, h, ppr)
                    hv = xxhash.xxh3_64_intdigest(stream)
                    tested += 1
                    if hv in TEX0:
                        hits_tex.append((fname, s, pc['off'], w, h, ppr, [r['name'] for r in TEX0[hv]][:3]))
                if pc['clut_cnt'] >= 256:
                    clut = data[pc['clut_off']:pc['clut_off'] + 1024]
                    arr = np.frombuffer(clut, dtype='<u4').copy()
                    for tag, cb in (('raw', clut), ('swz', arr[swizzle_perm(256)].astype('<u4').tobytes())):
                        ch = xxhash.xxh3_64_intdigest(cb)
                        if ch in CLUT:
                            hits_clut.append((tag, fname, s, pc['off'], CLUT[ch][:2]))
    print('per file 8bit candidates', dict(per_file))
    print('tested', tested)
    print('TEX0 hits', len(hits_tex))
    for h in hits_tex[:20]:
        print('  ', h)
    print('CLUT hits', len(hits_clut))
    for h in hits_clut[:20]:
        print('  ', h)


if __name__ == '__main__':
    main()
