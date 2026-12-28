"""Spatial analysis: where exactly does the linear nibble decode match the
dump index map? Reveals the true swizzle structure.
"""
import json, sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from verify_decode import clut_rgba

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'

dp = W + '88313c84eb18177d-a8f111bdd02e3c73-00006214.png'
arr = np.array(Image.open(dp).convert('RGBA'))
dh, dw = arr.shape[:2]
blob = open(D + 'KvMData.bin', 'rb').read()
info = scan(blob, 0)['pics'][0]
pal = clut_rgba(blob, info, info['clut_cnt'])[:16]
pal_i = pal.astype(np.int64)
pack_arr = pal_i[:, 0] * 65536 + pal_i[:, 1] * 256 + pal_i[:, 2]
dpack = arr[:, :, 0].astype(np.int64) * 65536 + arr[:, :, 1].astype(np.int64) * 256 + arr[:, :, 2]
s = np.argsort(pack_arr)
didx = s[np.clip(np.searchsorted(pack_arr[s], dpack.ravel()), 0, len(s) - 1)].reshape(dh, dw)
raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
nib = raw
hi, lo = (nib >> 4) & 0xF, nib & 0xF
lin = np.empty(dw * dh, dtype=np.uint8)
lin[0::2] = hi
lin[1::2] = lo
lin = lin.reshape(dh, dw)
m = (lin == didx)
print('overall:', m.mean())
# print match pattern in 16x16 blocks: fraction of matching cells
print('\nblock match fractions (16x16 blocks):')
for by in range(dh // 16):
    row = []
    for bx in range(dw // 16):
        cell = m[by*16:(by+1)*16, bx*16:(bx+1)*16]
        row.append(f'{cell.mean():.2f}')
    print(' '.join(row))
print('\nfirst 16 rows, first 64 cols match map (#=match):')
for y in range(16):
    print(''.join('#' if m[y, x] else '.' for x in range(64)))
# nibble position analysis: within each byte, is hi or lo correct?
even = m[np.arange(dh)[:, None], np.arange(0, dw, 2)[None, :]]
odd = m[np.arange(dh)[:, None], np.arange(1, dw, 2)[None, :]]
print('\neven-pixel match:', even.mean(), ' odd-pixel match:', odd.mean())
