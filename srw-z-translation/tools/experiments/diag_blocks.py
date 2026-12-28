"""Block-level matching: for each 16x16 dump block, find which 16x16 linear
block matches best. Reveals the tiling permutation of the image data.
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

# split both into 16x16 blocks
nb_y, nb_x = dh // 16, dw // 16
dblocks = np.array([didx[y*16:(y+1)*16, x*16:(x+1)*16] for y in range(nb_y) for x in range(nb_x)])
lblocks = np.array([lin[y*16:(y+1)*16, x*16:(x+1)*16] for y in range(nb_y) for x in range(nb_x)])
# score: dblock i vs lblock j
scores = np.zeros((len(dblocks), len(lblocks)), dtype=np.float32)
for i in range(len(dblocks)):
    for j in range(len(lblocks)):
        scores[i, j] = (dblocks[i] == lblocks[j]).mean()
best = scores.argmax(axis=1)
print('best linear block per dump block:')
for y in range(nb_y):
    print(best[y*nb_x:(y+1)*nb_x].tolist(), 'scores', np.round(scores[y*nb_x:(y+1)*nb_x, best[y*nb_x:(y+1)*nb_x]], 2).tolist())
print('\nidentity fraction:', np.mean(best == np.arange(len(dblocks))))
