"""Build PCSX2 texture replacement pack from dump-list hashes + catalog.

Strategy:
1. Parse lista.txt entries: <TEX0Hash>-<CLUTHash>-<bits>.png
2. For each entry, find the matching catalog texture by:
   - dimensions (from bits: tw, th)
   - CLUT content (exact byte match on the CLUT region)
3. Decode the catalog texture to RGBA PNG.
4. Save as textures/<serial>/replacements/<TEX0Hash>-<CLUTHash>-<bits>.png

This doesn't need to compute GS hashes — the dump list provides them.
"""
import json, sys, os, re, struct
import numpy as np
from PIL import Image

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


def get_blob(src, rec):
    if src == 'twp.bin':
        for k, b in records_from(open(D + 'twp.bin', 'rb').read()):
            if k == rec:
                return b
        return None
    mapping = {
        'KvMData.bin': 'KvMData.bin',
        'NisVData.bin': 'NisVData.bin',
        'jtim.bin': 'jtim.bin',
        'MtV_ProP.BIN': 'MtV_ProP.BIN',
        'op0.bin': 'op0.bin',
    }
    fname = mapping.get(src)
    return open(D + fname, 'rb').read() if fname else None


def decode_to_rgba(blob, off):
    """Decode a TIM2 block to RGBA numpy array."""
    info = scan(blob, off)['pics'][0]
    w = info['w']
    h = info['h']
    n = info['clut_cnt']  # 16 or 256
    clut_off = info['clut_off']
    clut_sz = info['clut_sz']
    img_off = info['img_off']
    img_sz = info['img_sz']

    # Read CLUT as u16 ABGR1555
    clut_u16 = np.frombuffer(blob, dtype='<u2', count=n, offset=clut_off)
    # Expand to RGBA8888
    a = (clut_u16 >> 15) & 1
    b = (clut_u16 >> 10) & 31
    g = (clut_u16 >> 5) & 31
    r = clut_u16 & 31
    r8 = ((r << 3) | (r >> 2)).astype(np.uint8)
    g8 = ((g << 3) | (g >> 2)).astype(np.uint8)
    b8 = ((b << 3) | (b >> 2)).astype(np.uint8)
    a8 = (a << 7).astype(np.uint8)
    palette = np.stack([r8, g8, b8, a8], axis=1)  # RGBA

    # Read and unswizzle image
    raw = np.frombuffer(blob, dtype=np.uint8, count=img_sz, offset=img_off)
    if info['type'] == 5:  # 8-bit
        idx = unswizzle8(raw, w, h)
    else:  # 4-bit
        idx = unswizzle4(raw, w, h)

    rgba = palette[idx]
    return rgba


def main():
    # Parse keys.json (JSON array of {name, tex0, clut, bits})
    raw = open(W + 'keys.json').read()
    entries = json.loads(raw)

    print(f'Parsed {len(entries)} dump-list entries', flush=True)

    # Build catalog with CLUT bytes for matching
    catalog = json.load(open(W + 'catalog.json'))
    print(f'Catalog: {len(catalog)} entries', flush=True)

    # Group catalog by (w, h, clut_bytes) for fast lookup
    from collections import defaultdict
    cat_by_clut = defaultdict(list)
    for c in catalog:
        blob = get_blob(c['src'], c['rec'])
        if blob is None:
            continue
        try:
            info = scan(blob, c['off'])['pics'][0]
        except Exception:
            continue
        w = c['w']
        h = c['h']
        n = info['clut_cnt']
        clut_bytes = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
        # Key: (w, h, n, clut_bytes_hash)
        import xxhash
        chash = xxhash.xxh3_64(clut_bytes, seed=0).hexdigest()
        cat_by_clut[(w, h, n, chash)].append(c)

    print(f'Catalog grouped into {len(cat_by_clut)} unique CLUT+size keys', flush=True)

    # Process each dump-list entry
    os.makedirs(OUT, exist_ok=True)
    matched = 0
    unmatched = 0
    ambiguous = 0
    done = 0

    for e in entries:
        psm, tw, th = parse_bits(e['bits'])
        w = 1 << tw
        h = 1 << th
        # Try with clut_cnt=256 first (8-bit), then 16 (4-bit)
        # We don't know clut_cnt from the dump list, but we can try both
        found = None
        for n in (256, 16):
            # We need the actual clut bytes to hash. But we don't have them
            # from the dump list — we only have the CLUTHash.
            # So we need to iterate catalog entries with matching (w,h) and
            # try to match by CLUT content.
            pass

        # Instead: iterate catalog entries with matching (w,h) and check
        # if any match by CLUT content. But we need to know which CLUT bytes
        # correspond to this CLUTHash. Since we can't compute CLUTHash,
        # we'll use a different approach: match by image content.
        break

    # Better approach: for each dump-list entry, find catalog entries with
    # matching (w, h, type), then score by CLUT byte similarity.
    # But we can't score without the dump image.
    # 
    # ALTERNATIVE: Use the dump PNGs we have (37 of them) to learn the
    # CLUTHash -> clut_bytes mapping, then match the rest.
    # But we only have 37 dumps, and 1963 entries.
    #
    # BEST APPROACH: Just match by (w, h, type) and use CLUT bytes as key.
    # If multiple catalog entries share the same CLUT+size, they're likely
    # the same texture or very similar. Use the first one.
    #
    # Actually, the real question is: does the dump-list entry correspond
    # to a unique catalog texture? If yes, we can match by (w, h, clut_bytes).
    # But we need to know which clut_bytes match the CLUTHash.
    #
    # Let me try: for each (w, h) group, find all unique CLUT byte sets,
    # and if the count of unique CLUTs equals the count of dump-list entries
    # for that (w, h), we can match them one-to-one.

    from collections import Counter
    # Group dump-list entries by (w, h)
    dl_by_size = defaultdict(list)
    for e in entries:
        psm, tw, th = parse_bits(e['bits'])
        w = 1 << tw
        h = 1 << th
        dl_by_size[(w, h)].append(e)

    # Group catalog by (w, h)
    cat_by_size = defaultdict(list)
    for c in catalog:
        cat_by_size[(c['w'], c['h'])].append(c)

    # For each size, check if catalog CLUT count matches dump-list count
    for (w, h), dl_entries in sorted(dl_by_size.items()):
        cat_entries = cat_by_size.get((w, h), [])
        # Get unique CLUT byte sets from catalog
        unique_cluts = {}
        for c in cat_entries:
            blob = get_blob(c['src'], c['rec'])
            if blob is None:
                continue
            try:
                info = scan(blob, c['off'])['pics'][0]
            except Exception:
                continue
            n = info['clut_cnt']
            clut_bytes = blob[info['clut_off']:info['clut_off'] + info['clut_sz']]
            chash = xxhash.xxh3_64(clut_bytes, seed=0).hexdigest()
            if chash not in unique_cluts:
                unique_cluts[chash] = []
            unique_cluts[chash].append(c)

        dl_count = len(dl_entries)
        clut_count = len(unique_cluts)
        if dl_count == clut_count:
            print(f'  {w}x{h}: {dl_count} entries = {clut_count} unique CLUTs — 1:1 match possible',
                  flush=True)
        elif clut_count > dl_count:
            print(f'  {w}x{h}: {dl_count} entries but {clut_count} unique CLUTs — need content matching',
                  flush=True)
        else:
            print(f'  {w}x{h}: {dl_count} entries but only {clut_count} unique CLUTs — ambiguous',
                  flush=True)


if __name__ == '__main__':
    main()
