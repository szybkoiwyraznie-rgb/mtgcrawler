"""Extract every TIM2 picture from the banlz records of twp.bin (and the
standalone TIM2 files), decode with the verified layout (image before CLUT),
and emit a catalog. Used to verify the decoder against PCSX2 dump PNGs.

Layout verified 2026-12-27: TIM2 header (48 B), then IMAGE data, then CLUT.
GS swizzle for PSMT8 (128x64 pages) / PSMT4 (128x128 pages) per PCSX2
GSTables.
"""
import struct, sys, os, glob, json
import numpy as np

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
import banlz
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def records_from(data):
    """Yield (record_index, blob) for every successfully decompressed record."""
    i = 0
    k = 0
    n = len(data)
    while i < n:
        j = i
        while j < n and data[j] == 0:
            j += 1
        if j >= n:
            break
        try:
            total, flags, p = banlz.parse_header(data, j)
            if total is None:
                i = j + 1
                continue
            out, nxt = banlz.decompress_stream(data, p, total)
            yield k, bytes(out)
            k += 1
            i = nxt
        except Exception:
            i = j + 1
            continue


def pics_in(blob, src, rec):
    starts = []
    i = blob.find(b'TIM2')
    while i != -1:
        starts.append(i)
        i = blob.find(b'TIM2', i + 1)
    for s in starts:
        try:
            info = scan(blob, s)
        except Exception:
            continue
        if info['npics'] > 4096 or info['npics'] == 0:
            continue
        for pc in info['pics']:
            yield src, rec, s, pc


def clut_rgba(blob, pc, n):
    """Read n palette entries. clut_type 1 = 16-bit ABGR1555."""
    if pc['clut_type'] == 3:
        raw = np.frombuffer(blob, dtype=np.uint8, count=n * 4,
                            offset=pc['clut_off']).reshape(n, 4).astype(np.int32)
        r, g, b, a = raw[:, 0], raw[:, 1], raw[:, 2], raw[:, 3]
        a = np.minimum(a * 2, 255)
    else:
        raw = np.frombuffer(blob, dtype='<u2', count=n,
                            offset=pc['clut_off']).astype(np.int32)
        r = (raw & 0x1F) << 3
        g = ((raw >> 5) & 0x1F) << 3
        b = ((raw >> 10) & 0x1F) << 3
        a = np.where(raw >> 15, 255, 0)
    return np.stack([r, g, b, a], axis=1).astype(np.uint8)


def decode_indexed(blob, pc, bits, swz_pal=False, nib_hi_first=True):
    w, h = pc['w'], pc['h']
    n = 256 if bits == 8 else 16
    pal = clut_rgba(blob, pc, pc['clut_cnt'])[:n]
    if swz_pal:
        # PS2 CLUT swizzle: swap 8-byte groups within each 32-byte block
        p = pal.copy()
        for base in range(0, n, 32):
            p[base + 8:base + 16] = pal[base + 16:base + 24]
            p[base + 16:base + 24] = pal[base + 8:base + 16]
        pal = p
    raw = np.frombuffer(blob, dtype=np.uint8, count=pc['img_sz'],
                        offset=pc['img_off'])
    if bits == 8:
        idx = unswizzle8(raw, w, h)
    else:
        idx = unswizzle4(raw, w, h)
    return pal[idx]


def main():
    catalog = []
    # standalone TIM2 files
    for f in sorted(glob.glob(D + '*.bin')):
        if os.path.basename(f) == 'twp.bin':
            continue
        data = open(f, 'rb').read()
        for src, rec, s, pc in pics_in(data, os.path.basename(f), -1):
            if pc['img_type'] in (4, 5):
                catalog.append(dict(src=src, rec=rec, off=s, type=pc['img_type'],
                                    w=pc['w'], h=pc['h'], clut_cnt=pc['clut_cnt']))
    # twp.bin records
    data = open(D + 'twp.bin', 'rb').read()
    for rec, blob in records_from(data):
        for src, r, s, pc in pics_in(blob, 'twp.bin', rec):
            if pc['img_type'] in (4, 5):
                catalog.append(dict(src=src, rec=r, off=s, type=pc['img_type'],
                                    w=pc['w'], h=pc['h'], clut_cnt=pc['clut_cnt']))
    print('catalog entries:', len(catalog))
    from collections import Counter
    print(Counter((c['type'], c['w'], c['h']) for c in catalog).most_common(12))
    json.dump(catalog, open('/home/user/mtgcrawler/srw-z-translation/local/work/catalog.json', 'w'))


if __name__ == '__main__':
    main()
