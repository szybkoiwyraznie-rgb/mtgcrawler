"""Extract ALL TIM2 bitmaps from SRW Z game files and upscale to 4K.

Scans every game file in local/inputs/data/ for TIM2 blocks,
decodes each to RGBA, and upscales to target resolution.

Output: textures/srw-z/all_textures/<src>_<off>_<w>x<h>_<type>.png
        textures/srw-z/all_textures_4k/<src>_<off>_<w>x<h>_<type>.png

Usage:
    python tools/extract_upscale_all.py --target-width 3840
    python tools/extract_upscale_all.py --target-width 1920 --no-4k
"""
import sys, os, json, argparse, struct
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
OUT_DIR = '/home/user/mtgcrawler/srw-z-translation/textures/srw-z/all_textures'
OUT_DIR_4K = '/home/user/mtgcrawler/srw-z-translation/textures/srw-z/all_textures_4k'

# All SRW Z game files
FILES = [
    'KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin',
    'twp.bin',
    'MtV_BGc.bin', 'stage.bin', 'MtV_Item.BIN', 'HSFC.BIN',
    'compdata.bn', 'MtVZknKW.bin', 'MtVZknPt.bin', 'MtVZknRt.bin',
    'MtV_ProS.BIN',
]


def load_blobs():
    """Load all game files into memory."""
    blobs = {}
    for f in FILES:
        path = D + f
        if os.path.exists(path):
            blobs[f] = open(path, 'rb').read()
            print(f'Loaded {f}: {len(blobs[f])} bytes', flush=True)
    return blobs


def find_tim2_blocks(blob, fname=''):
    """Find all TIM2 blocks in a blob by scanning for magic bytes.

    For twp.bin (compressed banlz records), decompress each record first
    and scan the decompressed data.
    """
    blocks = []
    if fname == 'twp.bin':
        # Decompress each banlz record and scan
        for rec_idx, rec_data in records_from(blob):
            i = rec_data.find(b'TIM2')
            while i != -1:
                off_in_rec = i
                try:
                    info = scan(rec_data, off_in_rec)
                    if info and info.get('pics'):
                        for pic in info['pics']:
                            if pic['w'] > 0 and pic['h'] > 0:
                                blocks.append({
                                    'off': off_in_rec,
                                    'rec': rec_idx,
                                    'rec_off': off_in_rec,
                                    **pic,
                                    '_data': rec_data,
                                })
                except Exception:
                    pass
                i = rec_data.find(b'TIM2', i + 1)
    else:
        i = blob.find(b'TIM2')
        while i != -1:
            off = i
            try:
                info = scan(blob, off)
                if info and info.get('pics'):
                    for pic in info['pics']:
                        if pic['w'] > 0 and pic['h'] > 0:
                            blocks.append({'off': off, **pic, '_data': blob})
            except Exception:
                pass
            i = blob.find(b'TIM2', i + 1)
    return blocks


def decode_tim2(blob, info):
    """Decode a TIM2 picture block to RGBA numpy array.
    Uses info['_data'] if available (decompressed record data), else blob."""
    data = info.get('_data', blob)
    w = info['w']
    h = info['h']
    n = info['clut_cnt']

    # Read CLUT as u16 ABGR1555
    clut_u16 = np.frombuffer(data, dtype='<u2', count=n, offset=info['clut_off'])
    # Expand to RGBA8888
    a = (clut_u16 >> 15) & 1
    b = (clut_u16 >> 10) & 31
    g = (clut_u16 >> 5) & 31
    r = clut_u16 & 31
    r8 = ((r << 3) | (r >> 2)).astype(np.uint8)
    g8 = ((g << 3) | (g >> 2)).astype(np.uint8)
    b8 = ((b << 3) | (b >> 2)).astype(np.uint8)
    a8 = (a << 7).astype(np.uint8)
    palette = np.stack([r8, g8, b8, a8], axis=1)

    # Read and unswizzle image
    # Pad buffer to full page size to avoid out-of-bounds in swizzle
    raw = np.frombuffer(data, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
    if info['img_type'] == 5:  # 8-bit: pad to page-aligned size
        pages_x = (w + 127) // 128
        pages_y = (h + 63) // 64
        needed = pages_x * pages_y * 8192
        if needed > raw.size:
            raw = np.concatenate([raw, np.zeros(needed - raw.size, dtype=np.uint8)])
    elif info['img_type'] == 4:  # 4-bit: pad to page-aligned size
        pages_x = (w + 127) // 128
        pages_y = (h + 127) // 128
        needed = pages_x * pages_y * 8192
        if needed > raw.size:
            raw = np.concatenate([raw, np.zeros(needed - raw.size, dtype=np.uint8)])
    if info['img_type'] == 5:  # 8-bit
        idx = unswizzle8(raw, w, h)
    elif info['img_type'] == 4:  # 4-bit
        idx = unswizzle4(raw, w, h)
    else:
        # 16-bit, 24-bit, 32-bit - not palette-based, handle differently
        # For non-palette types, the raw data is already pixel data
        if info['img_type'] == 1:  # 16-bit
            px = np.frombuffer(raw, dtype='<u2').reshape(h, w)
            # ABGR1555 -> RGBA
            pa = (px >> 15) & 1
            pb = (px >> 10) & 31
            pg = (px >> 5) & 31
            pr = px & 31
            rgba = np.stack([
                ((pr << 3) | (pr >> 2)).astype(np.uint8),
                ((pg << 3) | (pg >> 2)).astype(np.uint8),
                ((pb << 3) | (pb >> 2)).astype(np.uint8),
                (pa << 7).astype(np.uint8),
            ], axis=2)
            return rgba
        elif info['img_type'] == 2:  # 24-bit
            px = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)
            rgba = np.concatenate([px, np.full((h, w, 1), 255, dtype=np.uint8)], axis=2)
            return rgba
        elif info['img_type'] == 3:  # 32-bit
            px = np.frombuffer(raw, dtype='<u4').reshape(h, w)
            rgba = np.stack([
                (px & 0xFF).astype(np.uint8),
                ((px >> 8) & 0xFF).astype(np.uint8),
                ((px >> 16) & 0xFF).astype(np.uint8),
                ((px >> 24) & 0xFF).astype(np.uint8),
            ], axis=2)
            return rgba
        else:
            return None

    # Apply palette
    return palette[idx]


def upscale_rgba(rgba, target_w):
    """Upscale RGBA array to target width using NEAREST for indexed, LANCZOS for direct."""
    h, w = rgba.shape[:2]
    scale = target_w / w
    target_h = int(round(h * scale))
    img = Image.fromarray(rgba, 'RGBA')
    # Use NEAREST for palette-based (preserves crisp edges)
    # Use LANCZOS for direct RGB (smooth gradients)
    img_up = img.resize((target_w, target_h), Image.NEAREST)
    return np.array(img_up)


def main():
    parser = argparse.ArgumentParser(description='Extract and upscale all SRW Z textures')
    parser.add_argument('--target-width', type=int, default=3840, help='Target width (default: 3840 = 4K)')
    parser.add_argument('--no-4k', action='store_true', help='Skip 4K upscaling, only save original resolution')
    parser.add_argument('--limit', type=int, default=0, help='Limit number of textures')
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    if not args.no_4k:
        os.makedirs(OUT_DIR_4K, exist_ok=True)

    blobs = load_blobs()
    manifest = []
    total = 0
    skipped = 0

    for fname, blob in blobs.items():
        print(f'\nScanning {fname}...', flush=True)
        blocks = find_tim2_blocks(blob)
        print(f'  Found {len(blocks)} TIM2 blocks', flush=True)

        for b in blocks:
            off = b['off']
            w = b['w']
            h = b['h']
            img_type = b['img_type']

            # Skip tiny/invalid
            if w < 8 or h < 8:
                continue

            try:
                rgba = decode_tim2(blob, b)
                if rgba is None:
                    skipped += 1
                    continue
            except Exception as e:
                print(f'  ERROR decoding {fname} off={off}: {e}', flush=True)
                skipped += 1
                continue

            # Generate filename
            fname_out = f'{fname}_off{off}_{w}x{h}_t{img_type}.png'

            # Save original resolution
            img = Image.fromarray(rgba, 'RGBA')
            img.save(os.path.join(OUT_DIR, fname_out))

            # Upscale
            if not args.no_4k:
                rgba_up = upscale_rgba(rgba, args.target_width)
                img_up = Image.fromarray(rgba_up, 'RGBA')
                img_up.save(os.path.join(OUT_DIR_4K, fname_out))

            manifest.append({
                'source': fname,
                'offset': off,
                'w': w,
                'h': h,
                'img_type': img_type,
                'clut_cnt': b['clut_cnt'],
                'file': fname_out,
            })
            total += 1

            if total % 20 == 0:
                print(f'  extracted={total} skipped={skipped}', flush=True)
            if args.limit and total >= args.limit:
                break

        if args.limit and total >= args.limit:
            break

    # Save manifest
    manifest_path = os.path.join(OUT_DIR, 'manifest.json')
    json.dump(manifest, open(manifest_path, 'w'))
    print(f'\nDone: extracted={total} skipped={skipped}', flush=True)
    print(f'Manifest: {manifest_path}', flush=True)
    print(f'Originals: {OUT_DIR}', flush=True)
    if not args.no_4k:
        print(f'4K upscaled: {OUT_DIR_4K}', flush=True)


if __name__ == '__main__':
    main()
