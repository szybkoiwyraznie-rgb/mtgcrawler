"""Positive control by CONTENT (not hash): dumped PNGs (PCSX2 dump, RGBA) vs TIM2 8-bit textures + palette from ISO archives."""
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
    rgb = im[:, :, :3].reshape(-1, 3).astype(np.uint32)
    key = (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
    pngs[os.path.basename(p)] = (im.shape[1], im.shape[0], np.unique(key), key.reshape(im.shape[0], im.shape[1]))
print('pngs', len(pngs), flush=True)

def sizes(name):
    b = open(fm.D + name, 'rb').read()
    return struct.unpack('<%dI' % (len(b) // 4), b)

def records(archive, sizefile):
    a = open(fm.D + archive, 'rb').read()
    sz = sizes(sizefile)
    pos = 0
    for k in range(len(sz)):
        if sz[k] == 0:
            continue
        total, flags, i = banlz.parse_header(a, pos)
        out, end = banlz.decompress_stream(a, i, total)
        pos = end
        yield k, bytes(out)

def palettes_ok(palkeys, need):
    return np.isin(need, palkeys).all()

best = {}
t0 = time.time()
for arc, sf in [('tbg.bin', 'tbgsize.bin'), ('trb.bin', 'trbsize.bin'), ('tci.bin', 'tcisize.bin'), ('tici.bin', 'ticisize.bin'), ('twp.bin', 'twpsize.bin')]:
    try:
        n = 0
        for k, blob in records(arc, sf):
            for s, pc in fm.tim2_pics(blob):
                if pc['img_type'] != 5 or pc['clut_sz'] != 1024:
                    continue
                w, h = pc['w'], pc['h']
                cands = [nm for nm, v in pngs.items() if v[0] == w and v[1] == h]
                if not cands:
                    continue
                n += 1
                idx = np.frombuffer(blob[pc['img_off']:pc['img_off'] + pc['img_sz']], dtype=np.uint8)
                if idx.size < w * h:
                    continue
                idx = idx[:w * h].reshape(h, w)
                pal = np.frombuffer(blob[pc['clut_off']:pc['clut_off'] + 1024], dtype='<u4')
                pal = pal.reshape(-1, 4)[:, :3].astype(np.uint32)
                if pal.shape[0] < 256: continue
                pk = (pal[:, 0] << 16) | (pal[:, 1] << 8) | pal[:, 2]
                for nm in cands:
                    png_key = pngs[nm][3]
                    if not np.isin(pngs[nm][2], pk).all():
                        continue
                    # PS2 palette order variants: identity and 8-entry block swap (8..15 <-> 16..23)
                    perm = np.arange(len(pk))
                    for v in range(2):
                        p2 = pk.copy()
                        if v == 1 and len(pk) >= 32:
                            p2 = pk.copy(); 
                            for base in range(0, len(pk), 32):
                                p2[base+8:base+16], p2[base+16:base+24] = pk[base+16:base+24].copy(), pk[base+8:base+16].copy()
                        rgbimg = p2[idx]
                        score = float((rgbimg == png_key).mean())
                        key = nm
                        if score > best.get(key, (0,))[0]:
                            best[key] = (score, arc, k, s, w, h, v, pc['clut_sz'])
                        if score > 0.9:
                            print('MATCH', nm, arc, k, hex(s), w, h, 'variant', v, round(score, 4), flush=True)
        print('done', arc, 'pics', n, round(time.time() - t0, 1), flush=True)
    except Exception as e:
        print('ERR', arc, type(e).__name__, e, flush=True)
print('BEST per png:')
for nm in sorted(best, key=lambda x: -best[x][0]):
    print(round(best[nm][0], 4), nm[:40], best[nm][1:])
