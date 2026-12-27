"""Decompress Banpresto-LZ records of archives (tbg/trb/tci) using vendor banlz (read-only import),
find TIM2 textures inside, and match PCSX2 TEX0/CLUT hashes against the Korean key list."""
import sys, os, json, struct, collections
import numpy as np
import xxhash
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
import banlz
sys.path.insert(0, os.path.dirname(__file__))
from tim2_scan import scan
from gsdec import BLK8
from variants import swizzle_perm

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
keys = json.load(open('/home/user/mtgcrawler/srw-z-translation/local/work/keys.json'))
TEX0 = {}
CLUT = collections.defaultdict(list)
for r in keys:
    TEX0.setdefault(int(r['tex0'], 16), []).append(r['name'])
    CLUT[int(r['clut'], 16)].append(r['name'])


def block_stream(raw, w, h, ppr):
    out = []
    for by in range(h // 16):
        for bx in range(w // 16):
            page = (by // 4) * ppr + (bx // 8)
            blk = BLK8[by % 4, bx % 8]
            off = page * 8192 + blk * 256
            out.append(raw[off:off + 256])
    return b''.join(out)


def tim2_pics(blob):
    starts = []
    i = blob.find(b'TIM2')
    while i != -1:
        starts.append(i)
        i = blob.find(b'TIM2', i + 1)
    for s in starts:
        try:
            info = scan(blob, s)
        except Exception:
            continue
        if info['npics'] > 4096 or info['npics'] == 0:
            continue
        for pc in info['pics']:
            yield s, pc


def run(archive, sizefile, stats, hits):
    a = open(D + archive, 'rb').read()
    n = len(open(D + sizefile, 'rb').read()) // 4
    sizes = struct.unpack('<%dI' % n, open(D + sizefile, 'rb').read())
    pos = 0
    rec_ok = rec_fail = 0
    for k in range(n):
        if sizes[k] == 0:
            continue
        try:
            total, flags, i = banlz.parse_header(a, pos)
            out, end = banlz.decompress_stream(a, i, total)
            pos = end
            rec_ok += 1
        except Exception as e:
            rec_fail += 1
            stats['errors'][type(e).__name__] += 1
            break
        blob = bytes(out)
        for s, pc in tim2_pics(blob):
            if pc['img_type'] != 5:
                continue
            w, h = pc['w'], pc['h']
            if w % 16 or h % 16:
                continue
            stats['pics'][(w, h)] += 1
            raw = blob[pc['img_off']:pc['img_off'] + pc['img_sz']]
            for ppr in range(1, 9):
                hv = xxhash.xxh3_64_intdigest(block_stream(raw, w, h, ppr))
                stats['tested'] += 1
                if hv in TEX0:
                    hits.append(('TEX0', archive, k, s, w, h, ppr, TEX0[hv][:2]))
            if pc['clut_cnt'] >= 256:
                cl = blob[pc['clut_off']:pc['clut_off'] + 1024]
                arr = np.frombuffer(cl, dtype='<u4').copy()
                for tag, cb in (('raw', cl), ('swz', arr[swizzle_perm(256)].astype('<u4').tobytes())):
                    ch = xxhash.xxh3_64_intdigest(cb)
                    stats['clut_tested'] += 1
                    if ch in CLUT:
                        hits.append(('CLUT', tag, archive, k, CLUT[ch][:2]))
    stats['recs'][archive] = (rec_ok, rec_fail)


if __name__ == '__main__':
    stats = {'errors': collections.Counter(), 'pics': collections.Counter(), 'tested': 0,
             'clut_tested': 0, 'recs': {}}
    hits = []
    for arc, sz in [('tbg.bin', 'tbgsize.bin'), ('trb.bin', 'trbsize.bin'), ('tci.bin', 'tcisize.bin')]:
        run(arc, sz, stats, hits)
    print('records', stats['recs'])
    print('errors', dict(stats['errors']))
    print('8-bit pic sizes', stats['pics'].most_common(8))
    print('tex tested', stats['tested'], 'clut tested', stats['clut_tested'])
    print('HITS', len(hits))
    for h in hits[:40]:
        print('  ', h)
