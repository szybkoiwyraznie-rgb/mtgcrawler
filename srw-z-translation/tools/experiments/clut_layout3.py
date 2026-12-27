"""Identify exact CLUT u32 layout per PCSX2 ReadCLUT_T32_I8 / ReadCLUT_T32_I4.
ReadCLUT_T32_I8: for i in 0..255 step 16: ReadCLUT_T32_I4(&clut[min(i+offset,240)], &dst[i])
ReadCLUT_T32_I4: v0=s[0], v1=s[1], v2=s[32], v3=s[33]; sw16(v0,v2,v1,v3)
  d[0]=v0, d[1]=v1, d[2]=v2, d[3]=v3 (16 u32 entries = 16 colors)
"""
import sys
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def readclut_t32_i4(clut_bytes):
    """ReadCLUT_T32_I4: clut is u16* but treated as u32*.
    Reads s[0], s[1], s[32], s[33] (u32 at byte offsets 0,4,128,132).
    sw16 swaps 16-bit halves in pairs (v0,v2) and (v1,v3).
    Returns 16 u32 (ABGR8888 per entry, but let's check byte order).
    """
    u = np.frombuffer(clut_bytes[:136], dtype='<u4')
    v0 = u[0]
    v1 = u[1]
    v2 = u[32]
    v3 = u[33]

    # sw16(a,b): swap 16-bit halves. (a_hi, a_lo) <-> (b_lo, b_hi)?
    # GSVector4i::sw16(v0, v2) swaps the 16-bit halves of v0 and v2.
    # So: new_v0 = (v2_hi << 16) | v0_lo? No.
    # sw16 swaps: v0 becomes (v0_hi, v2_lo)?? Let me think.
    # GSVector sw16(x,y) -> x = (x_hi, y_lo), y = (y_hi, x_lo)? No.
    # Actually sw16 swaps the low 16 bits of x with high 16 of y, etc.
    # Standard: sw16(a,b): a' = (a & 0xFFFF0000) | (b & 0xFFFF); b' = (b & 0xFFFF0000) | (a & 0xFFFF)
    # Wait no. Let me check GSVector.h sw16.
    # Actually sw16(a,b) swaps the 16-bit halves BETWEEN the two vectors.
    # a' = (a_hi << 16) | b_lo
    # b' = (b_hi << 16) | a_lo

    def sw16(a, b):
        a_lo = (a & 0xFFFF).astype(np.uint64)
        a_hi = (a >> 16).astype(np.uint64)
        b_lo = (b & 0xFFFF).astype(np.uint64)
        b_hi = (b >> 16).astype(np.uint64)
        return ((a_hi << 16) | b_lo).astype(np.uint32), \
               ((b_hi << 16) | a_lo).astype(np.uint32)

    v0n, v2n = sw16(v0, v2)
    v1n, v3n = sw16(v1, v3)

    return np.array([v0n, v1n, v2n, v3n], dtype=np.uint32)


def readclut_t32_i8(clut_bytes, offset=0):
    """ReadCLUT_T32_I8: 256 entries, each 16 colors from ReadCLUT_T32_I4.
    offset = CSA & 15 (for CSM1). For CSM2, offset=0.
    """
    dst = np.empty(256, dtype=np.uint32)
    for i in range(0, 256, 16):
        s_off = min(i + offset, 240)
        # ReadCLUT_T32_I4 reads from clut + s_off (u16 offset, so byte offset = s_off*2)
        clut_slice = clut_bytes[s_off * 2:s_off * 2 + 136]
        if len(clut_slice) < 136:
            clut_slice = clut_slice.ljust(136, b'\x00')
        d16 = readclut_t32_i4(clut_slice)
        dst[i:i + 16] = d16
    return dst


def main():
    blob = open(D + 'KvMData.bin', 'rb').read()
    info = scan(blob, 335984)['pics'][0]
    co = info['clut_off']
    csz = info['clut_sz']
    print(f'clut_off={co} clut_sz={csz} clut_cnt={info["clut_cnt"]}')
    raw = blob[co:co + csz]

    # 8-bit: 256 entries = 512 bytes
    # ReadCLUT_T32_I8 with offset=0
    dst = readclut_t32_i8(raw)
    print(f'\n256 u32 entries, first 16:')
    for i in range(16):
        v = int(dst[i])
        b = v & 0xFF
        g = (v >> 8) & 0xFF
        r = (v >> 16) & 0xFF
        a = (v >> 24) & 0xFF
        print(f'  [{i:2d}] u32={v:08x} RGBA=({r:3d},{g:3d},{b:3d},{a:3d})')

    target = '1a270d97bd6f83a1'
    h = xxhash.xxh3_64(dst.tobytes(), seed=0).hexdigest()
    print(f'\nXXH3-64(256 u32, offset=0) = {h}  target={target}')

    # Also try offset = CSA (0 for CSM2)
    # Try without sw16 (direct)
    u = np.frombuffer(raw[:1024], dtype='<u4')
    h_direct = xxhash.xxh3_64(u.tobytes(), seed=0).hexdigest()
    print(f'XXH3-64(raw 256 u32) = {h_direct}')

    # Try: each entry as u32 = ABGR1555 expanded to ABGR8888 differently
    # The clut entries are u16 ABGR1555. ReadCLUT expands them.
    # Maybe the expansion is: each u16 -> 4 u32 (one per color channel replicated)?
    # No, ReadCLUT_T32_I4 produces 16 u32 from 16 u16 (one u32 per u16).
    # Each u32 = 32-bit RGBA. The u16 is 15-bit ABGR.
    # Expansion: R15 -> R8, G15 -> G8, B15 -> B8, A15 -> A8
    # u32 layout in GS: byte0=R, byte1=B, byte2=G, byte3=A? or RGBA?
    # From acbd(): A, B, C, D = alpha, blue, green, red (in GS convention)
    # So u32 = (alpha<<24) | (blue<<16) | (green<<8) | red

    # Let me also try: 16 u16 entries expanded to 16 u32 with direct byte replication
    u16 = np.frombuffer(raw[:512], dtype='<u2')
    # Expand each u16 ABGR1555 to u32 ABGR8888
    a = (u16 >> 15) & 1
    b = (u16 >> 10) & 31
    g = (u16 >> 5) & 31
    r = u16 & 31
    # Scale 5-bit to 8-bit: x * 255 / 31 or x * 8 (bit replicate)
    r8 = (r * 255 // 31).astype(np.uint32)
    g8 = (g * 255 // 31).astype(np.uint32)
    b8 = (b * 255 // 31).astype(np.uint32)
    a8 = (a * 255).astype(np.uint32)
    # u32 = (a8<<24)|(b8<<16)|(g8<<8)|r8
    u32 = (a8 << 24) | (b8 << 16) | (g8 << 8) | r8
    h2 = xxhash.xxh3_64(u32.tobytes(), seed=0).hexdigest()
    print(f'XXH3-64(256 u32 direct expand) = {h2}')

    # Try with bit replication (x*8+x//4? no, just x<<3 | x>>2)
    r8 = ((r << 3) | (r >> 2)).astype(np.uint32)
    g8 = ((g << 3) | (g >> 2)).astype(np.uint32)
    b8 = ((b << 3) | (b >> 2)).astype(np.uint32)
    a8 = (a << 7).astype(np.uint32)
    u32 = (a8 << 24) | (b8 << 16) | (g8 << 8) | r8
    h3 = xxhash.xxh3_64(u32.tobytes(), seed=0).hexdigest()
    print(f'XXH3-64(256 u32 bit-rep expand) = {h3}')

    # Try RGBA order
    u32_rgba = (a8 << 24) | (r8 << 16) | (g8 << 8) | b8
    h4 = xxhash.xxh3_64(u32_rgba.tobytes(), seed=0).hexdigest()
    print(f'XXH3-64(256 u32 RGBA order) = {h4}')


if __name__ == '__main__':
    main()
