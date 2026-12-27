"""Identify exact CLUT u32 layout per PCSX2 ReadCLUT_T32_I4.
Layout: read u32 at byte offsets 0,4,128,132 from the clut block,
then sw16 within pairs: (v0,v2) and (v1,v3), producing 16 u32 ABGR8888.
"""
import sys, struct
import numpy as np
import xxhash

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'


def clut_u32_ib4(raw16):
    """ReadCLUT_T32_I4: raw u16 array (16 entries). Returns 16 u32."""
    s = np.frombuffer(raw16, dtype='<u4')  # but this only reads 16 bytes
    # The real layout: u32 reads at byte offsets 0,4,128,132
    # So we need the full 256-byte clut region (4 u32 vectors at 0,4,128,132)
    # Reinterpret raw bytes as u32
    u = np.frombuffer(raw16, dtype='<u4')
    # v0 = u[0] (offset 0), v1 = u[1] (offset 4)
    # v2 = u[32] (offset 128), v3 = u[33] (offset 132)
    v0 = u[0]
    v1 = u[1]
    v2 = u[32]
    v3 = u[33]
    # sw16: swap 16-bit halves within pairs
    def sw16(a, b):
        a_lo = (a & 0xFFFF).astype(np.uint64)
        a_hi = (a >> 16).astype(np.uint64)
        b_lo = (b & 0xFFFF).astype(np.uint64)
        b_hi = (b >> 16).astype(np.uint64)
        return ((a_hi << 16) | a_lo).astype(np.uint32), ((b_hi << 16) | b_lo).astype(np.uint32)
    v0n, v2n = sw16(v0, v2)
    v1n, v3n = sw16(v1, v3)
    # d[0]=v0, d[1]=v1, d[2]=v2, d[3]=v3 -> but v1 is old v1 (not swapped with v0?)
    # From code: sw16(v0, v2, v1, v3) means pairs (v0,v2) and (v1,v3)
    # d[0]=v0(new), d[1]=v1(new), d[2]=v2(new), d[3]=v3(new)
    # Wait, the code does sw16(v0, v2, v1, v3) - 4 args. Let me check sw16 semantics.
    return np.array([v0n, v2n, v1n, v3n], dtype=np.uint32)


def main():
    blob = open(D + 'KvMData.bin', 'rb').read()
    info = scan(blob, 335984)['pics'][0]
    co = info['clut_off']
    csz = info['clut_sz']
    print(f'clut_off={co} clut_sz={csz} clut_cnt={info["clut_cnt"]}')
    raw = blob[co:co + csz]
    print(f'clut raw ({len(raw)} bytes):', raw[:64].hex())
    u16 = np.frombuffer(raw[:32], dtype='<u2')
    print('u16 entries:', u16.tolist())

    # ReadCLUT_T32_I4 reads u32 at byte offsets 0, 4, 128, 132
    # So we need at least 136 bytes. Our clut_sz is 32 - too small!
    # Check actual clut region size
    print('clut_sz is 32, but ReadCLUT needs 136 bytes...')

    # Maybe the clut is stored in a different region. Let's check the full clut area
    # In GS, the CLUT is always 4096*2 bytes allocated, but only 16 or 256 entries used
    # For 4-bit, 16 entries = 32 bytes. ReadCLUT_T32_I4 reads from a 256-byte region
    # The clut pointer is m_clut which points to the base of the allocated CLUT

    # Let me try: read 256 bytes starting at clut_off
    raw256 = blob[co:co + 256]
    u = np.frombuffer(raw256, dtype='<u4')
    v0 = u[0]   # offset 0
    v1 = u[1]   # offset 4
    v2 = u[32]  # offset 128
    v3 = u[33]  # offset 132

    def sw16_pair(a, b):
        a_lo = (a & 0xFFFF).astype(np.uint64)
        a_hi = (a >> 16).astype(np.uint64)
        b_lo = (b & 0xFFFF).astype(np.uint64)
        b_hi = (b >> 16).astype(np.uint64)
        return ((a_hi << 16) | b_lo).astype(np.uint32), ((b_hi << 16) | a_lo).astype(np.uint32)

    v0n, v2n = sw16_pair(v0, v2)
    v1n, v3n = sw16_pair(v1, v3)

    d = np.array([v0n, v1n, v2n, v3n], dtype=np.uint32)
    # Each u32 is ABGR8888: byte0=R, byte1=B, byte2=G, byte3=A (from acbd)
    # Actually from WriteCLUT_T32_I4_CSM1: acbd() then sw16. The resulting u32
    # has bytes [A, B, C, D] = [alpha, blue, green, red]? Let's check.
    # GSVector4i::acbd() extracts A, B, C, D bytes.
    # After expansion, each u32 = (A<<24)|(B<<16)|(C<<8)|D

    # The 16 u32 entries:
    print('16 u32 entries (ABGR8888 as bytes):')
    for i in range(16):
        v = int(d[i])
        r = v & 0xFF
        g = (v >> 8) & 0xFF
        b = (v >> 16) & 0xFF
        a = (v >> 24) & 0xFF
        print(f'  [{i:2d}] u32={v:08x} RGBA=({r:3d},{g:3d},{b:3d},{a:3d})')

    # Hash the 16 u32 as raw bytes
    h = xxhash.xxh3_64(d.tobytes(), seed=0).hexdigest()
    print(f'\nXXH3-64(16 u32) = {h}  target=1a270d97bd6f83a1')
    # Also try swapped
    d_sw = d.byteswap()
    h2 = xxhash.xxh3_64(d_sw.tobytes(), seed=0).hexdigest()
    print(f'XXH3-64(BE u32) = {h2}')

    # Try different d orderings
    d2 = np.array([v0n, v2n, v1n, v3n], dtype=np.uint32)
    print(f'XXH3-64(v0,v2,v1,v3) = {xxhash.xxh3_64(d2.tobytes(), seed=0).hexdigest()}')

    # Maybe the clut is stored elsewhere. Let's scan for 16-entry clut that produces target
    target = '1a270d97bd6f83a1'
    found = False
    # The clut block in TIM2 is 32 bytes for 16 entries.
    # But ReadCLUT_T32_I4 reads from m_clut base (256-byte region).
    # The TIM2 clut might be copied to a specific offset in the 256-byte region.
    # Try: clut entries at offset 0, with padding to 256 bytes
    raw_pad = raw + b'\x00' * (256 - len(raw))
    u = np.frombuffer(raw_pad, dtype='<u4')
    v0 = u[0]; v1 = u[1]; v2 = u[32]; v3 = u[33]
    v0n, v2n = sw16_pair(v0, v2)
    v1n, v3n = sw16_pair(v1, v3)
    d = np.array([v0n, v1n, v2n, v3n], dtype=np.uint32)
    print(f'XXH3-64(padded 256B) = {xxhash.xxh3_64(d.tobytes(), seed=0).hexdigest()}')


if __name__ == '__main__':
    main()
