"""PS2 GS swizzle decoder for PSMT8 / PSMT4 texture data stored in TIM2.

Tables are taken from PCSX2 GSTables.cpp (local/refs/pcsx2/GSTables.cpp).
Pixel address = page * page_bytes + block_index * block_bytes + within_block.
"""
import os, re
import numpy as np

REF = '/home/user/mtgcrawler/srw-z-translation/local/refs/pcsx2/GSTables.cpp'
_src = open(REF).read()


def _grab(name):
    m = re.search(name + r'\s*(\[[^\]]*\])*\s*=\s*\{(.*?)\n\};', _src, re.S)
    body = re.sub(r'//[^\n]*', '', m.group(2))
    return [int(x) for x in re.findall(r'\d+', body)]


COL8 = np.array(_grab('columnTable8'), dtype=np.int32).reshape(16, 16)   # byte in block
COL4 = np.array(_grab('columnTable4'), dtype=np.int32).reshape(16, 32)   # nibble in block
BLK8 = np.array([[0, 1, 4, 5, 16, 17, 20, 21], [2, 3, 6, 7, 18, 19, 22, 23],
                 [8, 9, 12, 13, 24, 25, 28, 29], [10, 11, 14, 15, 26, 27, 30, 31]], dtype=np.int32)
BLK4 = np.array([[0, 2, 8, 10], [1, 3, 9, 11], [4, 6, 12, 14], [5, 7, 13, 15],
                 [16, 18, 24, 26], [17, 19, 25, 27], [20, 22, 28, 30], [21, 23, 29, 31]], dtype=np.int32)


def _addr(w, h, bits):
    """Return array (h,w) of byte address (8-bit) or nibble address (4-bit) in the linear GS buffer.
    Clamps addresses to the valid range so non-multiple-of-128 widths don't overflow."""
    ys, xs = np.mgrid[0:h, 0:w]
    if bits == 8:
        pw, ph, bw_, bh_ = 128, 64, 16, 16
        blk, col, page_bytes, block_bytes = BLK8, COL8, 8192, 256
        ppr = (w + pw - 1) // pw
        page = (ys // ph) * ppr + (xs // pw)
        by = (ys % ph) // bh_
        bx = (xs % pw) // bw_
        within = col[ys % 16, xs % 16]
        addr = page * page_bytes + blk[by, bx] * block_bytes + within
        # Clamp to valid range (buffer is w*h bytes for 8-bit)
        return np.minimum(addr, w * h - 1)
    else:
        pw, ph, bw_, bh_ = 128, 128, 32, 16
        blk, col, page_bytes, block_bytes = BLK4, COL4, 8192, 256
        ppr = (w + pw - 1) // pw
        page = (ys // ph) * ppr + (xs // pw)
        by = (ys % ph) // bh_
        bx = (xs % pw) // bw_
        within = col[ys % 16, xs % 32]
        nib = page * page_bytes * 2 + blk[by, bx] * block_bytes * 2 + within
        # Clamp to valid range (buffer is w*h/2 bytes for 4-bit, so nibble max = w*h-1)
        return np.minimum(nib, w * h - 1)


def unswizzle8(raw_bytes, w, h):
    """raw_bytes: np.uint8 array of the GS buffer. Returns (h,w) indices."""
    addr = _addr(w, h, 8)
    return raw_bytes[addr]


def unswizzle4(raw_bytes, w, h):
    """raw_bytes: np.uint8 array; nibble addresses. Returns (h,w) indices 0..15."""
    nib = _addr(w, h, 4)
    byte = raw_bytes[nib >> 1]
    return np.where(nib & 1, byte >> 4, byte & 0x0F).astype(np.uint8)


if __name__ == '__main__':
    # quick sanity: bijection over one page
    a = _addr(128, 64, 8)
    print('8-bit page unique', np.unique(a).size, 'max', a.max())
    b = _addr(128, 128, 4)
    print('4-bit page unique', np.unique(b).size, 'max', b.max())
