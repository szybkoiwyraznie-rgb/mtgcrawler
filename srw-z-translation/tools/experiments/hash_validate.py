"""Validate the PCSX2 XXH3-64 TEX0/CLUT hash computation against the ground-
truth hashes embedded in the dump filenames: <TEX0Hash>-<CLUTHash>-<bits>.png

TEX0Hash = XXH3-64 over the unswizzled index buffer (1 byte/pixel, row-major,
pitch = width since all our widths are block-aligned).
CLUTHash = XXH3-64 over the raw CLUT block: 4bpp -> 16*4 B, 8bpp -> 256*4 B.
"""
import json, sys, os
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from verify_exhaustive import clut_rgba
from extract_catalog import records_from

W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def main():
    catalog = json.load(open(W + 'catalog.json'))
    blobs = {f: open(D + f, 'rb').read() for f in
             ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin')}
    twp_blobs = {}
    for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
        twp_blobs[k] = b

    def get_blob(c):
        if c['src'] == 'twp.bin':
            return twp_blobs.get(c['rec'])
        return blobs.get(c['src'])

    # verified matches from confirm_decode (dump, src, off, type)
    cases = [
        ('88313c84eb18177d-1a270d97bd6f83a1-00006214.png', 'KvMData.bin', 335984, 4),
        ('26ac327b608b28b0-83f56121facab242-00006214.png', 'KvMData.bin', 335984, 4),
        ('a32a4f1cda887999-eee74048dc21100e-00006264.png', 'jtim.bin', 3686608, 4),
        ('a32a4f1cda887999-4addb80b519f2433-00006264.png', 'twp.bin', 43696, 5),
    ]
    for name, src, off, typ in cases:
        blob = get_blob({'src': src, 'rec': -1, 'off': off})
        if blob is None:
            print(name, 'no blob'); continue
        info = scan(blob, off)['pics'][0]
        w, h = info['w'], info['h']
        raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
        # PCSX2 hashes raw GS blocks (file stores image in GS memory layout)
        tex0_hash = xxhash.xxh3_64(raw.tobytes(), seed=0).hexdigest()
        tex0_hash_unsw = xxhash.xxh3_64(
            (unswizzle4(raw, w, h) if typ == 4 else unswizzle8(raw, w, h)).tobytes(),
            seed=0).hexdigest()
        clut_raw = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
        # try CLUT layouts
        lay = {}
        lay['raw_u16_bytes'] = xxhash.xxh3_64(clut_raw, seed=0).hexdigest()
        lay['u32_le_u16_in_low'] = xxhash.xxh3_64(
            np.frombuffer(clut_raw, dtype='<u2').astype('<u4').tobytes(), seed=0).hexdigest()
        bits_field = name.split('-')[-1].split('.')[0]
        fn_tex0 = name.split('-')[0]
        fn_clut = name.split('-')[1]
        print(f'{name} (w={w} h={h} type={typ})')
        print(f'  TEX0  raw={tex0_hash} file={fn_tex0} match={tex0_hash == fn_tex0}')
        print(f'  TEX0  unsw={tex0_hash_unsw} match={tex0_hash_unsw == fn_tex0}')
        print(f'  CLUT raw_u16={lay["raw_u16_bytes"]} match={lay["raw_u16_bytes"] == fn_clut}')
        print(f'  CLUT u32_le  ={lay["u32_le_u16_in_low"]} match={lay["u32_le_u16_in_low"] == fn_clut}')


if __name__ == '__main__':
    main()
