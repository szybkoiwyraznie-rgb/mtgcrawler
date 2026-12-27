import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from tim2_scan import scan
from variants import clut_rgba, indexed_pics, DATA
from gsdec import unswizzle8, unswizzle4


def pick(fname, which, want_bits):
    data = open(os.path.join(DATA, fname), 'rb').read()
    starts = []
    i = data.find(b'TIM2')
    while i != -1:
        starts.append(i)
        i = data.find(b'TIM2', i + 1)
    info = scan(data, starts[which])
    cands = [p for p in indexed_pics(info) if (p['img_type'] == 5) == (want_bits == 8)]
    return data, cands[0]


def render(data, pc, bits, swz):
    n = 256 if bits == 8 else 16
    pal = clut_rgba(data, pc, pc['clut_cnt'], swz)[:n]
    w, h = pc['w'], pc['h']
    if bits == 8:
        raw = np.frombuffer(data, dtype=np.uint8, count=pc['img_sz'], offset=pc['img_off'])
        idx = unswizzle8(raw, w, h)
    else:
        raw = np.frombuffer(data, dtype=np.uint8, count=pc['img_sz'], offset=pc['img_off'])
        idx = unswizzle4(raw, w, h)
    return pal[idx]


if __name__ == '__main__':
    tests = [('jtim.bin', 2, 8), ('jtim.bin', 3, 8), ('KvMData.bin', 0, 4), ('op0.bin', 0, 8)]
    tiles = []
    for fname, which, bits in tests:
        data, pc = pick(fname, which, bits)
        for swz in (False, True):
            tiles.append(render(data, pc, bits, swz))
        print(fname, which, 'bits', bits, pc['w'], pc['h'], 'clut_type', pc['clut_type'])
    W = 512; H = 256
    sheet = Image.new('RGBA', (W * 2 + 10, (H + 10) * len(tests)), (60, 60, 60, 255))
    k = 0
    for ti in range(len(tests)):
        for j in range(2):
            t = tiles[k]; k += 1
            im = Image.fromarray(t, 'RGBA')
            sheet.paste(im, (j * (W + 10), ti * (H + 10)), im)
    sheet.thumbnail((1400, 1400))
    sheet.save('/home/user/mtgcrawler/srw-z-translation/local/work/test_gs_sheet.png')
    print('ok')
