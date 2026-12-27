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
    a = im[:, :, 3]
    rgb = im[:, :, :3].reshape(-1, 3).astype(np.uint32)
    key = (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
    pngs[os.path.basename(p)] = dict(w=im.shape[1], h=im.shape[0], key=key, alpha=a, uniq=np.unique(key))
print('alpha stats sample', {n[:12]: (int(v['alpha'].min()), int(v['alpha'].max()), len(v['uniq'])) for n, v in list(pngs.items())[:5]})
def records(archive, sizefile):
    a = open(fm.D + archive, 'rb').read()
    sz = struct.unpack('<%dI' % (len(open(fm.D + sizefile,'rb').read()) // 4), open(fm.D + sizefile,'rb').read())
    pos = 0
    for k in range(len(sz)):
        if sz[k] == 0: continue
        total, flags, i = banlz.parse_header(a, pos)
        out, end = banlz.decompress_stream(a, i, total); pos = end
        yield k, bytes(out)
bestov = collections.defaultdict(lambda: (0.0, None))
cnt = collections.Counter()
for arc, sf in [('trb.bin', 'trbsize.bin'), ('tci.bin', 'tcisize.bin'), ('tici.bin', 'ticisize.bin')]:
    for k, blob in records(arc, sf):
        for s, pc in fm.tim2_pics(blob):
            if pc['img_type'] != 5 or pc['clut_sz'] != 1024: continue
            w, h = pc['w'], pc['h']
            cands = [n for n, v in pngs.items() if v['w'] == w and v['h'] == h]
            if not cands: continue
            cnt['pics_sized'] += 1
            pal = np.frombuffer(blob[pc['clut_off']:pc['clut_off'] + 1024], dtype=np.uint8).reshape(256, 4)[:, :3].astype(np.uint32)
            pk = (pal[:, 0] << 16) | (pal[:, 1] << 8) | pal[:, 2]
            for n in cands:
                ov = float(np.isin(pngs[n]['key'], pk).mean())
                if ov > bestov[n][0]: bestov[n] = (ov, (arc, k, hex(s)))
print(cnt)
for n in sorted(bestov, key=lambda x: -bestov[x][0]):
    print(round(bestov[n][0], 3), n[:36], bestov[n][1])
