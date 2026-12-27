import sys, os, glob, struct, collections, time
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm
import banlz
PNG_DIR = '/home/user/mtgcrawler/srw-z-translation/local/inputs/dump/png/'
pngs = {}
for p in sorted(glob.glob(PNG_DIR + '*.png')):
    im = np.array(Image.open(p).convert('RGBA'))
    rgb = im[:, :, :3].astype(np.uint32)
    key = (rgb[:, :, 0] << 16) | (rgb[:, :, 1] << 8) | rgb[:, :, 2]
    u, c = np.unique(key, return_counts=True)
    if len(u) < 10: continue
    pngs[os.path.basename(p)] = dict(w=im.shape[1], h=im.shape[0], key=key, base=c.max() / key.size)
print('informative pngs', len(pngs), flush=True)
def records(archive, sizefile):
    a = open(fm.D + archive, 'rb').read()
    raw = open(fm.D + sizefile, 'rb').read()
    sz = struct.unpack('<%dI' % (len(raw) // 4), raw)
    pos = 0
    for k in range(len(sz)):
        if sz[k] == 0: continue
        total, flags, i = banlz.parse_header(a, pos)
        out, end = banlz.decompress_stream(a, i, total); pos = end
        yield k, bytes(out)
def swz(pk):
    p2 = pk.copy()
    for base in range(0, 256, 32):
        p2[base+8:base+16] = pk[base+16:base+24]; p2[base+16:base+24] = pk[base+8:base+16]
    return p2
best = {}
t0 = time.time()
for arc, sf in [('tbg.bin','tbgsize.bin'),('trb.bin','trbsize.bin'),('tci.bin','tcisize.bin'),('tici.bin','ticisize.bin'),('twp.bin','twpsize.bin')]:
    try:
        for k, blob in records(arc, sf):
            for s, pc in fm.tim2_pics(blob):
                if pc['img_type'] != 5 or pc['clut_sz'] != 1024: continue
                w, h = pc['w'], pc['h']
                cands = [n for n, v in pngs.items() if v['w'] == w and v['h'] == h]
                if not cands: continue
                if pc['img_off'] + w*h > len(blob): continue
                idx = np.frombuffer(blob[pc['img_off']:pc['img_off'] + w*h], dtype=np.uint8).reshape(h, w)
                pal = np.frombuffer(blob[pc['clut_off']:pc['clut_off'] + 1024], dtype=np.uint8).reshape(256, 4)[:, :3].astype(np.uint32)
                pk = (pal[:, 0] << 16) | (pal[:, 1] << 8) | pal[:, 2]
                for n in cands:
                    for v, p in (('id', pk), ('swz', swz(pk))):
                        sc = float((p[idx] == pngs[n]['key']).mean())
                        if sc > best.get(n, (0,))[0]:
                            best[n] = (sc, arc, k, hex(s), v, pngs[n]['base'])
        print('done', arc, round(time.time()-t0,1), flush=True)
    except Exception as e:
        print('ERR', arc, type(e).__name__, e, flush=True)
for n in sorted(best, key=lambda x: -(best[x][0]-best[x][5])):
    b = best[n]; print(round(b[0],4), 'base', round(b[5],3), n[:36], b[1:5], flush=True)
