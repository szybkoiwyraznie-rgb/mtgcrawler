"""Row/column permutation analysis: find which rows/cols of the decoded
index map match the dump's index map under the linear nibble reading.
"""
import json, sys, glob, os
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle4

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def main():
    catalog = json.load(open(W + 'catalog.json'))
    blobs = {f: open(D + f, 'rb').read() for f in
             ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin')}
    dp = W + '88313c84eb18177d-a8f111bdd02e3c73-00006214.png'
    arr = np.array(Image.open(dp).convert('RGBA'))
    dh, dw = arr.shape[:2]
    c = next(cc for cc in catalog
             if cc['src'] == 'KvMData.bin' and cc['off'] == 0 and (cc['w'], cc['h']) == (dw, dh))
    blob = blobs['KvMData.bin']
    info = scan(blob, c['off'])['pics'][0]
    # palette from CLUT (image-before-CLUT layout)
    from verify_decode import clut_rgba
    pal = clut_rgba(blob, info, info['clut_cnt'])[:16]
    pal_i = pal.astype(np.int64)
    pack_arr = pal_i[:, 0] * 65536 + pal_i[:, 1] * 256 + pal_i[:, 2]
    dpack = arr[:, :, 0].astype(np.int64) * 65536 + arr[:, :, 1].astype(np.int64) * 256 + arr[:, :, 2]
    s = np.argsort(pack_arr)
    didx = s[np.clip(np.searchsorted(pack_arr[s], dpack.ravel()), 0, len(s) - 1)].reshape(dh, dw)
    raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
    nib = raw
    hi, lo = (nib >> 4) & 0xF, nib & 0xF
    hf = np.empty(w := dw * dh, dtype=np.uint8)
    hf[0::2] = hi
    hf[1::2] = lo
    lin = hf.reshape(dh, dw)
    print('overall exact:', np.mean(lin == didx))
    # per-row exact rates
    rowmatch = np.array([np.mean(lin[y] == didx[y]) for y in range(dh)])
    print('rows fully matching:', int((rowmatch == 1.0).sum()))
    print('rowmatch first 16:', np.round(rowmatch[:16], 2))
    print('rowmatch pattern (0/1 at >0.9):', ''.join('1' if m > 0.9 else '0' for m in rowmatch[:32]))
    # per-col
    colmatch = np.array([np.mean(lin[:, x] == didx[:, x]) for x in range(dw)])
    print('cols fully matching:', int((colmatch == 1.0).sum()))
    print('colmatch first 16:', np.round(colmatch[:16], 2))
    # try reversed rows
    print('reversed rows:', np.mean(lin[::-1] == didx))
    # try unswizzle4
    idx4 = unswizzle4(raw, dw, dh)
    print('unswizzle4 exact:', np.mean(idx4 == didx))
    rm4 = np.array([np.mean(idx4[y] == didx[y]) for y in range(dh)])
    print('unsw4 rowmatch first 16:', np.round(rm4[:16], 2))


if __name__ == '__main__':
    main()
