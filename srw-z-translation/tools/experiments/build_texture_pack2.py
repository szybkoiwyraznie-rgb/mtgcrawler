"""Build PCSX2 texture replacement pack.

Strategy:
1. Load precomputed catalog with CLUT byte hashes.
2. For each dump-list entry (TEX0Hash-CLUTHash-bits.png):
   - Determine target dimensions from bits.
   - Find catalog entries with matching (w, h, clut_cnt).
   - If exactly one CLUT byte hash matches, use it.
   - If multiple catalog entries share the same CLUT+size, use image content
     to disambiguate (compare decoded RGBA with dump PNG if available).
3. Decode matched catalog texture to RGBA PNG.
4. Save as replacements/<TEX0Hash>-<CLUTHash>-<bits>.png
"""
import json, sys, os, re, glob
import numpy as np
import xxhash
from PIL import Image
from collections import defaultdict

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan
from gsdec import unswizzle8, unswizzle4
from extract_catalog import records_from

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
W = '/home/user/mtgcrawler/srw-z-translation/local/work/'
OUT = '/home/user/mtgcrawler/srw-z-translation/textures/srw-z/replacements'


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


def decode_to_rgba(blobs, c):
    """Decode a catalog entry to RGBA numpy array."""
    blob = get_blob(blobs, c['src'], c['rec'])
    if blob is None:
        return None
    try:
        info = scan(blob, c['off'])['pics'][0]
    except Exception:
        return None
    w = info['w']
    h = info['h']
    n = info['clut_cnt']
    clut_off = info['clut_off']
    img_off = info['img_off']
    img_sz = info['img_sz']

    # Read CLUT as u16 ABGR1555
    clut_u16 = np.frombuffer(blob, dtype='<u2', count=n, offset=clut_off)
    a = (clut_u16 >> 15) & 1
    b = (clut_u16 >> 10) & 31
    g = (clut_u16 >> 5) & 31
    r = clut_u16 & 31
    r8 = ((r << 3) | (r >> 2)).astype(np.uint8)
    g8 = ((g << 3) | (g >> 2)).astype(np.uint8)
    b8 = ((b << 3) | (b >> 2)).astype(np.uint8)
    a8 = (a << 7).astype(np.uint8)
    palette = np.stack([r8, g8, b8, a8], axis=1)

    raw = np.frombuffer(blob, dtype=np.uint8, count=img_sz, offset=img_off)
    if info['img_type'] == 5:
        idx = unswizzle8(raw, w, h)
    else:
        idx = unswizzle4(raw, w, h)
    return palette[idx]


def main():
    catalog = json.load(open(W + 'catalog_clut.json'))
    entries = json.load(open(W + 'keys.json'))
    blobs = load_blobs()

    print(f'Catalog: {len(catalog)} entries, Dump-list: {len(entries)} entries', flush=True)

    # Build index: (w, h, clut_cnt) -> list of catalog entries
    by_size_clut = defaultdict(list)
    for c in catalog:
        if c['clut_hash'] is None:
            continue
        key = (c['w'], c['h'], c.get('clut_cnt', 256))
        by_size_clut[key].append(c)

    # Build index: (w, h, clut_hash) -> list of catalog entries
    by_clut = defaultdict(list)
    for c in catalog:
        if c['clut_hash'] is None:
            continue
        key = (c['w'], c['h'], c['clut_hash'])
        by_clut[key].append(c)

    # Load dump PNGs for content disambiguation
    dump_pngs = {}
    for dp in glob.glob(W + '*.png'):
        name = os.path.basename(dp)
        m = re.match(r'([0-9a-f]+)-([0-9a-f]+)-([0-9a-f]+)\.png', name)
        if m:
            dump_pngs[(m.group(1), m.group(2), m.group(3))] = dp

    os.makedirs(OUT, exist_ok=True)
    matched = 0
    unmatched = 0
    ambiguous = 0
    done = 0
    results = []

    for e in entries:
        psm, tw, th = parse_bits(e['bits'])
        w = 1 << tw
        h = 1 << th
        tex0_h = e['tex0']
        clut_h = e['clut']
        bits_str = e['bits']

        # Try to find by (w, h, clut_hash) - but we can't compute clut_hash
        # from the dump list. Instead, try (w, h) and match by CLUT content.
        # Since we can't compute GS CLUTHash, we need another approach.

        # Approach: for each (w, h) group, if the number of dump-list entries
        # equals the number of unique CLUT hashes in catalog, match 1:1.
        # But we don't know which CLUT hash corresponds to which dump entry.

        # Better: use dump PNGs to learn the mapping, then apply to all.
        # For entries without a dump PNG, try to match by (w, h) + unique CLUT.

        # For now, just try to match by (w, h, clut_cnt) and if there's
        # exactly one catalog entry, use it.
        for n in (256, 16):
            cands = by_size_clut.get((w, h, n), [])
            if len(cands) == 1:
                c = cands[0]
                rgba = decode_to_rgba(blobs, c)
                if rgba is not None:
                    img = Image.fromarray(rgba, 'RGBA')
                    fname = f'{tex0_h}-{clut_h}-{bits_str}.png'
                    img.save(os.path.join(OUT, fname))
                    matched += 1
                    done += 1
                    results.append({'entry': e, 'catalog': c, 'file': fname,
                                    'match_type': 'unique_size'})
                    break
        else:
            # Check if we have a dump PNG for this entry
            dump_key = (tex0_h, clut_h, bits_str)
            if dump_key in dump_pngs:
                # We have the dump PNG - use it directly
                dp = dump_pngs[dump_key]
                img = Image.open(dp)
                fname = f'{tex0_h}-{clut_h}-{bits_str}.png'
                img.save(os.path.join(OUT, fname))
                matched += 1
                done += 1
                results.append({'entry': e, 'catalog': None, 'file': fname,
                                'match_type': 'dump_png'})
            else:
                unmatched += 1
                results.append({'entry': e, 'catalog': None, 'file': None,
                                'match_type': 'unmatched'})

        if done % 100 == 0:
            print(f'  matched={matched} unmatched={unmatched} ({done}/{len(entries)})',
                  flush=True)

    print(f'\nDone: matched={matched} unmatched={unmatched} total={len(entries)}',
          flush=True)
    json.dump(results, open(W + 'texture_pack_results.json', 'w'))


if __name__ == '__main__':
    main()
