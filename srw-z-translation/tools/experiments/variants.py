import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from tim2_scan import scan

DATA = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data'


def swizzle_perm(n):
    idx = np.arange(n)
    perm = idx.copy()
    if n == 256:
        for base in range(0, 256, 32):
            perm[base + 8:base + 16] = idx[base + 16:base + 24]
            perm[base + 16:base + 24] = idx[base + 8:base + 16]
    return perm


def clut_rgba(data, pc, n, swz):
    if pc['clut_type'] == 3:  # 32-bit RGBA
        raw = np.frombuffer(data, dtype=np.uint8, count=n * 4, offset=pc['clut_off']).reshape(n, 4).astype(np.int32)
        r, g, b, a = raw[:, 0], raw[:, 1], raw[:, 2], raw[:, 3]
        a = np.minimum(a * 2, 255)
    else:  # 16-bit ABGR1555
        raw = np.frombuffer(data, dtype='<u2', count=n, offset=pc['clut_off']).astype(np.int32)
        r = (raw & 0x1F) << 3
        g = ((raw >> 5) & 0x1F) << 3
        b = ((raw >> 10) & 0x1F) << 3
        a = np.where(raw >> 15, 255, 255)
    pal = np.stack([r, g, b, a], axis=1).astype(np.uint8)
    if swz:
        pal = pal[swizzle_perm(n)]
    return pal


def indices(data, pc, bits, nib_hi_first):
    w, h = pc['w'], pc['h']
    if bits == 8:
        return np.frombuffer(data, dtype=np.uint8, count=w * h, offset=pc['img_off']).reshape(h, w)
    raw = np.frombuffer(data, dtype=np.uint8, count=w * h // 2, offset=pc['img_off'])
    out = np.empty(raw.size * 2, dtype=np.uint8)
    if nib_hi_first:
        out[0::2] = raw >> 4
        out[1::2] = raw & 0x0F
    else:
        out[0::2] = raw & 0x0F
        out[1::2] = raw >> 4
    return out.reshape(h, w)


def render(data, pc, bits, swz, nib):
    n = 256 if bits == 8 else 16
    pal = clut_rgba(data, pc, pc['clut_cnt'], swz)[:n]
    idx = indices(data, pc, bits, nib)
    return pal[idx]


def indexed_pics(info):
    return [p for p in info['pics'] if p['clut_cnt'] > 0 and p['img_type'] in (4, 5)]


if __name__ == '__main__':
    fname = sys.argv[1]
    which = int(sys.argv[2])  # index of TIM2 start
    data = open(os.path.join(DATA, fname), 'rb').read()
    starts = []
    i = data.find(b'TIM2')
    while i != -1:
        starts.append(i)
        i = data.find(b'TIM2', i + 1)
    info = scan(data, starts[which])
    cands = indexed_pics(info)
    if not cands:
        print('no indexed pic in this TIM2'); sys.exit(0)
    pc = cands[0]
    bits = 8 if pc['img_type'] == 5 else 4
    print('w,h', pc['w'], pc['h'], 'bits', bits, 'clut_cnt', pc['clut_cnt'], 'clut_type', pc['clut_type'])
    tiles = []
    for swz in (False, True):
        for nib in ((True, False) if bits == 4 else (True,)):
            tiles.append(render(data, pc, bits, swz, nib))
    out_dir = '/home/user/mtgcrawler/srw-z-translation/local/work'
    W = pc['w']; H = pc['h']
    sheet = Image.new('RGBA', (W * len(tiles) + 10 * len(tiles), H), (60, 60, 60, 255))
    for k, t in enumerate(tiles):
        im = Image.fromarray(t, 'RGBA')
        sheet.paste(im, (k * (W + 10), 0), im)
    sheet.thumbnail((1400, 700))
    sheet.save(os.path.join(out_dir, f'variants_{fname}_{which}.png'))
    print('saved', len(tiles), 'variants')
