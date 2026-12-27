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
    u = np.unique(key)
    if len(u) < 10: continue
    pngs[os.path.basename(p)] = dict(w=im.shape[1], h=im.shape[0], key=key, nu=len(u), base=np.unique(key, return_counts=True)[1].max()/key.size)
print('informative', len(pngs), flush=True)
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
best = {}; ncand = collections.Counter()
for arc, sf in [('tbg.bin','tbgsize.bin'),('trb.bin','trbsize.bin'),('tci.bin','tcisize.bin'),('tici.bin','ticisize.bin'),('twp.bin','twpsize.bin')]:
    for k, blob in records(arc, sf):
        for s, pc in fm.tim2_pics(blob):
            if pc['img_type'] != 4: continue
            w, h = pc['w'], pc['h']
            cands = [n for n, v in pngs.items() if v['w'] == w and v['h'] == h]
            if not cands: continue
            nbytes = w*h//2
            if pc['img_off'] + nbytes > len(blob) or pc['clut_sz'] < 64: continue
            ncand['pics'] += 1
            by = np.frombuffer(blob[pc['img_off']:pc['img_off']+nbytes], dtype=np.uint8)
            idx = np.stack([by & 0xF, by >> 4], -1).reshape(h, w)   # low nibble first (PS2 TIM2)
            idx_alt = np.stack([by >> 4, by & 0xF], -1).reshape(h, w)
            pal = np.frombuffer(blob[pc['clut_off']:pc['clut_off']+64], dtype=np.uint8).reshape(16, 4)[:, :3].astype(np.uint32)
            pk = (pal[:,0]<<16)|(pal[:,1]<<8)|pal[:,2]
            for n in cands:
                for vv, ix in (('lo', idx), ('hi', idx_alt)):
                    sc = float((pk[ix] == pngs[n]['key']).mean())
                    if sc > best.get(n, (0,))[0]: best[n] = (sc, arc, k, hex(s), vv, pngs[n]['base'], pngs[n]['nu'])
print(ncand, flush=True)
for n in sorted(best, key=lambda x: -(best[x][0]-best[x][5])):
    b = best[n]; print(round(b[0],4), 'base', round(b[5],3), 'ncol', b[6], n[:36], b[1:5], flush=True)
