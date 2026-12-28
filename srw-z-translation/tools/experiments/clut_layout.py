"""Brute-force the GS-memory u32 CLUT layout: given raw u16 CLUT bytes from
the TIM2 file and the target CLUTHash from a dump filename, find which
u32 conversion produces the matching XXH3-64.
"""
import sys, struct
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def expand_abgr1555_u32(u16):
    """u16 ABGR1555 -> u32 RGBA8888 (R,G,B,A each 8-bit)."""
    u16 = int(u16)
    r = (u16 & 0x1F) << 3
    g = ((u16 >> 5) & 0x1F) << 3
    b = ((u16 >> 10) & 0x1F) << 3
    a = 255 if (u16 >> 15) else 0
    return (a << 24) | (r << 16) | (g << 8) | b


def main():
    # 4bpp case: KvMData.bin off 335984, target CLUTHash 1a270d97bd6f83a1
    blob = open(D + 'KvMData.bin', 'rb').read()
    info = scan(blob, 335984)['pics'][0]
    raw = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
    u16 = np.frombuffer(raw, dtype='<u2')
    target = '1a270d97bd6f83a1'
    n16 = 16
    variants = {}
    # 0. raw u16 bytes + zero padding to 64 B (GS memory zeroed beyond entries)
    variants['raw_u16_pad0'] = raw[:32] + b'\x00' * 32
    # 1. raw u16 bytes as-is (64 B = 32 u16 = 16 u32, little-endian pairing)
    variants['raw_u16'] = raw[:64]
    # 2. u16 -> u32 low half (each entry alone, 16 entries = 64 B)
    variants['u32_low'] = u16[:n16].astype('<u4').tobytes()
    # 3. u16 -> u32 high half
    variants['u32_high'] = (u16[:n16].astype(np.uint64) << 16).astype('<u4').tobytes()
    # 3b. u16 high + zero low
    variants['u32_high_pad'] = np.array([int(v) << 16 for v in u16[:n16]], dtype='<u4').tobytes()
    # 4. expanded RGBA8888 u32
    e = np.array([expand_abgr1555_u32(v) for v in u16[:n16]], dtype='<u4')
    variants['u32_rgba8'] = e.tobytes()
    # 5. expanded with alpha in low byte (BGRA)
    def bgra(v):
        e = expand_abgr1555_u32(v)
        return ((e & 0xFF) << 24) | (((e >> 16) & 0xFF) << 16) | (((e >> 8) & 0xFF) << 8) | ((e >> 24) & 0xFF)
    e2 = np.array([bgra(v) for v in u16[:n16]], dtype='<u4')
    variants['u32_bgra8'] = e2.tobytes()
    # 7. each u16 repeated: low16 + same u16 high16
    rep = (u16[:n16].astype(np.uint64) | (u16[:n16].astype(np.uint64) << 16)).astype('<u4')
    variants['u32_rep'] = rep.tobytes()
    for k, v in variants.items():
        h = xxhash.xxh3_64(v, seed=0).hexdigest()
        print(f'{k}: {h} match={h == target}')
    # also try 256-entry hash (maybe 4bpp hashes full 256)
    print('--- 256-entry variants (target from 8bpp dumps would differ; skip)')
    # 9. u16 in low, but reading as big-endian u32
    variants['u32_low_be'] = u16[:n16].astype('>u4').tobytes()
    h = xxhash.xxh3_64(variants['u32_low_be'], seed=0).hexdigest()
    print(f'u32_low_be: {h} match={h == target}')


if __name__ == '__main__':
    main()
