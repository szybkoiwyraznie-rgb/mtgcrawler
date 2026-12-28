"""Solve for the row permutation: for each dump row, find which linear row
matches best. If bijective, apply and re-check.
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
hi, lo = (raw >> 4) & 0xF, raw & 0xF
lin = np.empty(dw * dh, dtype=np.uint8)
lin[0::2] = hi
lin[1::2] = lo
lin = lin.reshape(dh, dw)
# score matrix: match(lin[y], didx[y']) per row pair
match = np.zeros((dh, dh), dtype=np.float32)
for y in range(dh):
    row = lin[y]
    for yp in range(dh):
        match[y, yp] = (row == didx[yp]).mean()
# best source row per dump row
best = match.argmax(axis=0)
print('best source per dump row (first 32):', best[:32])
print('unique sources used:', np.unique(best).size, 'of', dh)
# row identity check
print('match[best[y], y] per row (first 32):', np.round(match[best, np.arange(dh)], 3)[:32])
# is best[y] == y for most?
print('fraction best[y]==y:', np.mean(best == np.arange(dh)))
# try: maybe rows are grouped: for each block of 16 rows?
print('\nbest-source map (16 rows x 16-row blocks, counts of each source within block):')
for y0 in range(0, dh, 16):
    print('dump rows', y0, '-', y0 + 15, '-> sources', best[y0:y0+16].tolist())
