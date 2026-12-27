import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from tim2_scan import scan

DATA = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data'


def bpp_of(pc):
    return pc['img_sz'] * 8 // (pc['w'] * pc['h'])


def rd_clut(data, pc):
    n = pc['clut_cnt']
    raw = np.frombuffer(data, dtype='<u2', count=n, offset=pc['clut_off']) if pc['clut_sz'] >= 2 * n else None
    if raw is None:
        return None
    r = (raw & 0x1F) << 3
    g = ((raw >> 5) & 0x1F) << 3
    b = ((raw >> 10) & 0x1F) << 3
    a = np.where(raw >> 15, 255, 255)  # alpha bit later, keep opaque for preview
    return np.stack([r, g, b, a], axis=1).astype(np.uint8)


def decode(data, pc):
    w, h = pc['w'], pc['h']
    bpp = bpp_of(pc)
    raw = np.frombuffer(data, dtype=np.uint8, count=pc['img_sz'], offset=pc['img_off'])
    if bpp == 8:
        idx = raw.reshape(h, w)
        pal = rd_clut(data, pc)
        if pal is None:
            return None
        return pal[idx]
    if bpp == 4:
        lo = raw & 0x0F
        hi = raw >> 4
        idx = np.empty(raw.size * 2, dtype=np.uint8)
        idx[0::2] = lo
        idx[1::2] = hi
        idx = idx.reshape(h, w)
        pal = rd_clut(data, pc)
        if pal is None:
            return None
        return pal[idx]
    if bpp == 16:
        px = np.frombuffer(data, dtype='<u2', count=w * h, offset=pc['img_off']).reshape(h, w)
        r = (px & 0x1F) << 3
        g = ((px >> 5) & 0x1F) << 3
        b = ((px >> 10) & 0x1F) << 3
        out = np.stack([r, g, b, np.full_like(r, 255)], axis=2)
        return out.astype(np.uint8)
    if bpp == 32:
        px = np.frombuffer(data, dtype=np.uint8, count=w * h * 4, offset=pc['img_off']).reshape(h, w, 4)
        return px.copy()
    if bpp == 24:
        px = np.frombuffer(data, dtype=np.uint8, count=w * h * 3, offset=pc['img_off']).reshape(h, w, 3)
        return np.dstack([px, np.full((h, w), 255, np.uint8)])
    return None


if __name__ == '__main__':
    fname, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    data = open(os.path.join(DATA, fname), 'rb').read()
    starts = []
    i = data.find(b'TIM2')
    while i != -1:
        starts.append(i)
        i = data.find(b'TIM2', i + 1)
    n = 0
    for k, s in enumerate(starts):
        try:
            info = scan(data, s)
        except Exception:
            continue
        for j, pc in enumerate(info['pics']):
            arr = decode(data, pc)
            if arr is None:
                continue
            Image.fromarray(arr, 'RGBA').save(os.path.join(out_dir, f'{fname}_{k:03d}_{j}.png'))
            n += 1
    print(fname, 'decoded', n)
