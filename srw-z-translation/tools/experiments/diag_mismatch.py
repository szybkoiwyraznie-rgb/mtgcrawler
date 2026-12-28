"""Where do the mismatches occur for the best matches? Spatial pattern."""
import json, sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle4
from verify_exhaustive import clut_rgba

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'

name = '88313c84eb18177d-1a270d97bd6f83a1-00006214.png'
arr = np.array(Image.open(W + name).convert('RGBA'))
dh, dw = arr.shape[:2]
blob = open(D + 'KvMData.bin', 'rb').read()
info = scan(blob, 335984)['pics'][0]
pal = clut_rgba(blob, info, info['clut_cnt'])[:16]
raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
idx = unswizzle4(raw, dw, dh)
img = pal[idx]
bad = (img != arr).any(axis=2)
print('mismatch fraction:', bad.mean())
# spatial distribution
print('mismatch by 16x16 block:')
for y in range(dh // 16):
    row = []
    for x in range(dw // 16):
        row.append(f'{bad[y*16:(y+1)*16, x*16:(x+1)*16].mean():.2f}')
    print(' '.join(row))
# how many dump pixels use palette index >= 16?
s = np.argsort(pal[:, 0].astype(np.int64) * 65536 + pal[:, 1].astype(np.int64) * 256 + pal[:, 2])
dpack = arr[:, :, 0].astype(np.int64) * 65536 + arr[:, :, 1].astype(np.int64) * 256 + arr[:, :, 2]
didx = s[np.clip(np.searchsorted((pal[:, 0].astype(np.int64) * 65536 + pal[:, 1].astype(np.int64) * 256 + pal[:, 2])[s], dpack.ravel()), 0, 15)].reshape(dh, dw)
print('dump uses indices:', np.unique(didx))
print('decoded uses indices:', np.unique(idx))
