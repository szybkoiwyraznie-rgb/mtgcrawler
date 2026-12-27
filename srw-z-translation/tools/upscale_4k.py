"""4K upscaling pipeline for SRW Z textures.

Strategy: upscale the indexed texture by upscaling the index map (nearest
or guided) and then re-applying the palette, preserving crisp color edges.
For the PCSX2 texture replacement pack, we generate 4K PNGs from the
decoded catalog textures.

The replacement pack uses filenames <TEX0Hash>-<CLUTHash>-<bits>.png.
PCSX2 matches replacements by filename, so the upscaled version replaces
the original at 4K resolution.

Output: textures/srw-z/replacements_4k/<TEX0Hash>-<CLUTHash>-<bits>.png
"""
import json, sys, os, re, argparse
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
IN_DIR = '/home/user/mtgcrawler/srw-z-translation/textures/srw-z/replacements'
OUT_DIR = '/home/user/mtgcrawler/srw-z-translation/textures/srw-z/replacements_4k'

TARGET_W = 3840  # 4K width


def parse_bits(bits_str):
    b = int(bits_str, 16)
    psm = b & 63
    tw = (b >> 6) & 15
    th = (b >> 10) & 15
    return psm, tw, th


def load_blobs():
    blobs = {}
    for f in ('KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin'):
        blobs[f] = open(D + f, 'rb').read()
    twp_blobs = {}
    for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
        twp_blobs[k] = b
    blobs['twp.bin'] = twp_blobs
    return blobs


def get_blob(blobs, src, rec):
    if src == 'twp.bin':
        return blobs['twp.bin'].get(rec)
    return blobs.get(src)


def decode_index_and_palette(blobs, c):
    """Decode a catalog entry to (index_map, palette_rgba)."""
    blob = get_blob(blobs, c['src'], c['rec'])
    if blob is None:
        return None, None
    info = scan(blob, c['off'])['pics'][0]
    w, h = info['w'], info['h']
    n = info['clut_cnt']

    # Palette
    clut_u16 = np.frombuffer(blob, dtype='<u2', count=n, offset=info['clut_off'])
    a = (clut_u16 >> 15) & 1
    b = (clut_u16 >> 10) & 31
    g = (clut_u16 >> 5) & 31
    r = clut_u16 & 31
    r8 = ((r << 3) | (r >> 2)).astype(np.uint8)
    g8 = ((g << 3) | (g >> 2)).astype(np.uint8)
    b8 = ((b << 3) | (b >> 2)).astype(np.uint8)
    a8 = (a << 7).astype(np.uint8)
    palette = np.stack([r8, g8, b8, a8], axis=1)

    # Index map
    raw = np.frombuffer(blob, dtype=np.uint8, count=info['img_sz'], offset=info['img_off'])
    if info['img_type'] == 5:
        idx = unswizzle8(raw, w, h)
    else:
        idx = unswizzle4(raw, w, h)

    return idx, palette


def upscale_indexed(idx, palette, target_w=3840, method='edge_guided'):
    """Upscale an indexed texture to target width, preserving color edges.

    Methods:
    - 'nearest': simple nearest-neighbor upscale of the index map
    - 'edge_guided': edge-aware upscaling using PIL's resize with NEAREST
      on the index map, then apply palette
    """
    h, w = idx.shape
    scale = target_w / w
    target_h = int(round(h * scale))

    # Upscale the index map using NEAREST (preserves exact indices)
    idx_img = Image.fromarray(idx.astype(np.uint8), 'L')
    idx_up = idx_img.resize((target_w, target_h), Image.NEAREST)
    idx_up = np.array(idx_up)

    # Apply palette
    rgba = palette[idx_up]
    return rgba


def upscale_dump_png(src_path, out_path, target_w=3840):
    """Upscale a rendered dump PNG (RGBA) using Lanczos for smooth results."""
    img = Image.open(src_path).convert('RGBA')
    scale = target_w / img.width
    target_h = int(round(img.height * scale))
    img_up = img.resize((target_w, target_h), Image.LANCZOS)
    img_up.save(out_path)


def main():
    parser = argparse.ArgumentParser(description='Upscale SRW Z textures to 4K')
    parser.add_argument('--method', default='nearest', choices=['nearest', 'lanczos'])
    parser.add_argument('--target-width', type=int, default=3840)
    parser.add_argument('--limit', type=int, default=0, help='Limit number of textures')
    parser.add_argument('--from-png', action='store_true',
                        help='Upscale from existing replacement PNGs instead of catalog')
    parser.add_argument('--include-dumps', action='store_true',
                        help='Also upscale dump PNGs (portraits, backgrounds) not in the pack')
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)

    done = 0
    skipped = 0

    # Phase 1: upscale catalog textures (mech textures from Korean list)
    blobs = load_blobs()
    catalog = json.load(open(W + 'catalog_clut.json'))
    results = json.load(open(W + 'texture_pack_results.json'))

    for r in results:
        if r['match_type'] != 'unique_size':
            skipped += 1
            continue
        e = r['entry']
        c = r['catalog']
        fname = r['file']

        if args.from_png:
            src_png = os.path.join(IN_DIR, fname)
            if not os.path.exists(src_png):
                skipped += 1
                continue
            img = Image.open(src_png).convert('RGBA')
            if args.method == 'lanczos':
                target_w = args.target_width
                scale = target_w / img.width
                target_h = int(round(img.height * scale))
                img_up = img.resize((target_w, target_h), Image.LANCZOS)
            else:
                target_w = args.target_width
                scale = target_w / img.width
                target_h = int(round(img.height * scale))
                img_up = img.resize((target_w, target_h), Image.NEAREST)
            img_up.save(os.path.join(OUT_DIR, fname))
        else:
            idx, palette = decode_index_and_palette(blobs, c)
            if idx is None:
                skipped += 1
                continue
            rgba = upscale_indexed(idx, palette, args.target_width, args.method)
            img = Image.fromarray(rgba, 'RGBA')
            img.save(os.path.join(OUT_DIR, fname))

        done += 1
        if done % 100 == 0:
            print(f'  upscaled={done} skipped={skipped}', flush=True)
        if args.limit and done >= args.limit:
            break

    print(f'\nPhase 1 done: upscaled={done} skipped={skipped}', flush=True)

    # Phase 2: upscale dump PNGs (portraits, backgrounds) not in the pack
    if args.include_dumps:
        print('Phase 2: upscaling dump PNGs (portraits/backgrounds)...', flush=True)
        pack_files = set(os.path.basename(f) for f in glob.glob(IN_DIR + '/*.png'))
        dump_count = 0
        dump_skipped = 0
        for dp in sorted(glob.glob(W + '*.png')):
            name = os.path.basename(dp)
            if name in pack_files:
                dump_skipped += 1
                continue
            out_path = os.path.join(OUT_DIR, name)
            try:
                upscale_dump_png(dp, out_path, args.target_width)
                dump_count += 1
            except Exception as e:
                print(f'  ERROR {name}: {e}', flush=True)
                dump_skipped += 1
            if dump_count % 10 == 0:
                print(f'  dumps upscaled={dump_count} skipped={dump_skipped}', flush=True)
        print(f'Phase 2 done: dumps upscaled={dump_count} skipped={dump_skipped}', flush=True)
        done += dump_count
        skipped += dump_skipped

    print(f'\nTotal: upscaled={done} skipped={skipped}', flush=True)


if __name__ == '__main__':
    main()
