"""Scan ALL SRW Z game files for TIM2 blocks and extract textures.

Scans every .bin/.BIN/.bn file in local/inputs/data/ for TIM2 blocks,
records their positions, and exports a catalog of all found textures.
"""
import sys, os, json

sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/vendor/retro-trans/tools')
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/tools/experiments')
from tim2_scan import scan

D = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data/'
W = '/home/user/mtgcrawler/srw-z-translation/local/work/'

# All game files to scan
files = [
    'KvMData.bin', 'NisVData.bin', 'jtim.bin', 'MtV_ProP.BIN', 'op0.bin',
    'twp.bin',
    'MtV_BGc.bin', 'stage.bin', 'MtV_Item.BIN', 'HSFC.BIN',
    'compdata.bn', 'MtVZknKW.bin', 'MtVZknPt.bin', 'MtVZknRt.bin',
    'MtV_ProS.BIN',
]


def find_tim2_blocks(blob):
    """Scan a blob for TIM2 blocks by looking for the magic bytes 'TIM2'."""
    blocks = []
    i = blob.find(b'TIM2')
    while i != -1:
        off = i
        try:
            info = scan(blob, off)
            if info and info.get('pics'):
                for pic in info['pics']:
                    if pic['w'] > 0 and pic['h'] > 0 and pic['w'] <= 1024 and pic['h'] <= 1024:
                        blocks.append({'off': off, **pic})
        except Exception:
            pass
        i = blob.find(b'TIM2', i + 1)
    return blocks


def main():
    all_blocks = []
    for fname in files:
        path = D + fname
        if not os.path.exists(path):
            print(f'MISSING: {fname}', flush=True)
            continue
        blob = open(path, 'rb').read()
        print(f'Scanning {fname} ({len(blob)} bytes)...', flush=True)
        blocks = find_tim2_blocks(blob)
        print(f'  Found {len(blocks)} TIM2 blocks', flush=True)
        for b in blocks:
            all_blocks.append({
                'file': fname,
                'off': b['off'],
                'w': b['w'],
                'h': b['h'],
                'clut_cnt': b['clut_cnt'],
                'clut_type': b['clut_type'],
                'img_type': b['img_type'],
                'clut_off': b['clut_off'],
                'clut_sz': b['clut_sz'],
                'img_off': b['img_off'],
                'img_sz': b['img_sz'],
            })

    print(f'\nTotal TIM2 blocks across all files: {len(all_blocks)}', flush=True)

    # Group by size
    from collections import Counter
    sizes = Counter()
    for b in all_blocks:
        sizes[(b['w'], b['h'], b['img_type'])] += 1
    print('\nBy size/type:')
    for (w, h, t), c in sorted(sizes.items()):
        print(f'  {w}x{h} type={t}: {c}')

    json.dump(all_blocks, open(W + 'all_tim2_blocks.json', 'w'))
    print(f'\nSaved to {W}all_tim2_blocks.json')


if __name__ == '__main__':
    main()
