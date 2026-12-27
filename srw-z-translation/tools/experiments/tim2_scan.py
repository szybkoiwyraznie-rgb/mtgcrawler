import struct, sys, glob, os, collections

IMG_TYPES = {0: '?', 1: '16bit', 2: '24bit', 3: '32bit', 4: '4bit', 5: '8bit'}


def scan(data, base):
    """Parse a TIM2 file starting at base. Returns the list of picture dicts."""
    assert data[base:base + 4] == b'TIM2', (base, data[base:base + 4])
    version, fmt = data[base + 4], data[base + 5]
    npics = struct.unpack_from('<H', data, base + 6)[0]
    pics = []
    p = base + 16
    for _ in range(npics):
        total, clut_sz, img_sz = struct.unpack_from('<III', data, p)
        hdr_sz, clut_cnt = struct.unpack_from('<HH', data, p + 12)
        pfmt, mip, clut_type, img_type = data[p + 16], data[p + 17], data[p + 18], data[p + 19]
        w, h = struct.unpack_from('<HH', data, p + 20)
        # Layout in this game's TIM2 files (verified 2026-12-27 against
        # PCSX2 dump PNGs): header (48 B), then IMAGE data, then CLUT.
        # (Standard TIM2 has CLUT first; these files do not.)
        pics.append(dict(off=p, total=total, clut_sz=clut_sz, img_sz=img_sz, hdr=hdr_sz,
                         clut_cnt=clut_cnt, mip=mip, clut_type=clut_type, img_type=img_type,
                         w=w, h=h, img_off=p + hdr_sz, clut_off=p + hdr_sz + img_sz))
        if total == 0:
            break
        p += total
    return dict(version=version, fmt=fmt, npics=npics, pics=pics)


if __name__ == '__main__':
    d = '/home/user/mtgcrawler/srw-z-translation/local/inputs/data'
    for f in sys.argv[1:] or sorted(glob.glob(d + '/*')):
        data = open(f, 'rb').read()
        starts = []
        i = data.find(b'TIM2')
        while i != -1:
            starts.append(i)
            i = data.find(b'TIM2', i + 1)
        summ = collections.Counter()
        ok = bad = 0
        for s in starts:
            try:
                r = scan(data, s)
                for pc in r['pics']:
                    key = (IMG_TYPES.get(pc['img_type'], pc['img_type']), pc['w'], pc['h'], pc['clut_cnt'], pc['mip'])
                    summ[key] += 1
                ok += 1
            except Exception:
                bad += 1
        print(os.path.basename(f), 'TIM2 starts', len(starts), 'parsed', ok, 'bad', bad)
        for k, v in summ.most_common(12):
            print('   ', k, 'x', v)
