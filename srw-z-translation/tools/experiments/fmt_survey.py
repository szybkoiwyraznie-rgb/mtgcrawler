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
    if len(np.unique(key)) < 10: continue
    pngs[os.path.basename(p)] = dict(w=im.shape[1], h=im.shape[0], key=key)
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
survey = collections.Counter(); best = {}
for arc, sf in [('tbg.bin','tbgsize.bin'),('trb.bin','trbsize.bin'),('tci.bin','tcisize.bin'),('tici.bin','ticisize.bin'),('twp.bin','twpsize.bin')]:
    for k, blob in records(arc, sf):
        for s, pc in fm.tim2_pics(blob):
            survey[(pc['img_type'], pc['w'], pc['h'])] += 1
            if pc['img_type'] not in (2, 3): continue
            w, h = pc['w'], pc['h']
            cands = [n for n, v in pngs.items() if v['w'] == w and v['h'] == h]
            if not cands or pc['img_off'] + w*h*(4 if pc['img_type']==3 else 2) > len(blob): continue
            if pc['img_type'] == 3:
                px = np.frombuffer(blob[pc['img_off']:pc['img_off']+w*h*4], dtype=np.uint8).reshape(h, w, 4)[:, :, :3].astype(np.uint32)
            else:
                v16 = np.frombuffer(blob[pc['img_off']:pc['img_off']+w*h*2], dtype='<u2').reshape(h, w).astype(np.uint32)
                px = np.stack([((v16 & 0x1f) << 3), (((v16 >> 5) & 0x1f) << 3), (((v16 >> 10) & 0x1f) << 3)], -1)
            pk = (px[:, :, 0] << 16) | (px[:, :, 1] << 8) | px[:, :, 2]
            for n in cands:
                sc = float((pk == pngs[n]['key']).mean())
                if sc > best.get(n, (0,))[0]: best[n] = (sc, arc, k, hex(s), pc['img_type'])
print('survey (type,w,h): count, top 15')
for kk, v in survey.most_common(15): print(kk, v)
print('png sizes with no 8-bit candidates among dump:', sorted(set((v['w'],v['h']) for v in pngs.values())))
for n in sorted(best, key=lambda x:-best[x][0]): print(round(best[n][0],4), n[:36], best[n][1:])
print('informative PNG count', len(pngs), 'with direct-colour candidates', len(best))
