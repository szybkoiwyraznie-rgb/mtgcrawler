import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from test_gs import pick
from gsdec import unswizzle8, unswizzle4

tests = [('jtim.bin', 2, 8), ('jtim.bin', 3, 8), ('op0.bin', 0, 8), ('KvMData.bin', 0, 4)]
tiles = []
for fname, which, bits in tests:
    data, pc = pick(fname, which, bits)
    raw = np.frombuffer(data, dtype=np.uint8, count=pc['img_sz'], offset=pc['img_off'])
    idx = unswizzle8(raw, pc['w'], pc['h']) if bits == 8 else unswizzle4(raw, pc['w'], pc['h'])
    scale = 1 if bits == 8 else 17
    g = (idx.astype(np.uint16) * scale).astype(np.uint8)
    tiles.append(Image.fromarray(g, 'L'))
    print(fname, which, 'index min/max', int(idx.min()), int(idx.max()), 'distinct', int(np.unique(idx).size))
W = sum(t.width for t in tiles) + 10 * len(tiles)
H = max(t.height for t in tiles)
sheet = Image.new('L', (W, H), 60)
x = 0
for t in tiles:
    sheet.paste(t, (x, 0)); x += t.width + 10
sheet.thumbnail((1400, 700))
sheet.save('/home/user/mtgcrawler/srw-z-translation/local/work/index_view.png')
print('ok')
