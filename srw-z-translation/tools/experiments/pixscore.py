import sys, os, glob, struct, collections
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
    pngs[os.path.basename(p)] = dict(w=im.shape[1], h=im.shape[0], key=(rgb[:, :, 0] << 16) | (rgb[:, :, 1] << 8) | rgb[:, :, 2], alpha=im[:, :, 3])
def records(archive, sizefile):
    a = open(fm.D + archive, 'rb').read()
    raw = open(fm.D + sizefile,'rb').read()
    sz = struct.unpack('<%dI' % (len(raw) // 4), raw)
    pos = 0
    for k in range(len(sz)):
        if sz[k] == 0: continue
        total, flags, i = banlz.parse_header(a, pos)
        out, end = banlz.decompress_stream(a, i, total); pos = end
        yield k, bytes(out)
def ps2_swizzle(pk):
    p2 = pk.copy()
    for base in range(0, 256, 32):
        p2[base+8:base+16] = pk[base+16:base+24]
        p2[base+16:base+24] = pk[base+8:base+16]
    return p2
best = {}
for arc, sf in [('trb.bin', 'trbsize.bin'), ('tci.bin', 'tcisize.bin'), ('tici.bin', 'ticisize.bin')]:
    for k, blob in records(arc, sf):
        for s, pc in fm.tim2_pics(blob):
            if pc['img_type'] != 5 or pc['clut_sz'] != 1024: continue
            w, h = pc['w'], pc['h']
            cands = [n for n, v in pngs.items() if v['w'] == w and v['h'] == h]
            if not cands: continue
            idx = np.frombuffer(blob[pc['img_off']:pc['img_off'] + w*h], dtype=np.uint8).reshape(h, w)
            pal = np.frombuffer(blob[pc['clut_off']:pc['clut_off'] + 1024], dtype=np.uint8).reshape(256, 4)[:, :3].astype(np.uint32)
            pk = (pal[:, 0] << 16) | (pal[:, 1] << 8) | pal[:, 2]
            for n in cands:
                key = pngs[n]['key']
                for v, p in (('id', pk), ('swz', ps2_swizzle(pk))):
                    sc = float((p[idx] == key).mean())
                    if sc > best.get(n, (0,))[0]:
                        best[n] = (sc, arc, k, hex(s), v)
for n in sorted(best, key=lambda x: -best[x][0]):
    print(round(best[n][0], 4), n[:36], best[n][1:])
