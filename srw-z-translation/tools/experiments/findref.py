import sys, struct, collections
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm, banlz, gsdec
ref = np.array(Image.open('/home/user/mtgcrawler/srw-z-translation/local/inputs/samples/1ac866a6f07aa832-f19592c3c61ef60f-00006253.png').convert('RGB')).astype(np.float32)
ref = ref.reshape(256, 4, 512, 4, 3).mean(axis=(1, 3))   # 512x256 box-downscale
def pswz(pal):
    p = pal.copy()
    for b in range(0, 256, 32):
        p[b+8:b+16] = pal[b+16:b+24]; p[b+16:b+24] = pal[b+8:b+16]
    return p
best = []
def records(arc, sf):
    a = open(fm.D+arc,'rb').read(); raw=open(fm.D+sf,'rb').read()
    sz = struct.unpack('<%dI'%(len(raw)//4), raw); pos=0
    for k in range(len(sz)):
        if sz[k]==0: continue
        total,flags,i = banlz.parse_header(a,pos); o,end = banlz.decompress_stream(a,i,total); pos=end
        yield k, bytes(o)
n = 0
for arc, sf in [('trb.bin','trbsize.bin'),('tbg.bin','tbgsize.bin'),('tci.bin','tcisize.bin')]:
    for k, blob in records(arc, sf):
        for s, pc in fm.tim2_pics(blob):
            if pc['img_type']!=5 or pc['w']!=512 or pc['h']!=256 or pc['clut_sz']!=1024: continue
            w,h=512,256; img=pc['off']+pc['hdr']; clut=img+pc['img_sz']
            if clut+1024 > len(blob): continue
            src = np.frombuffer(blob[img:img+w*h], dtype=np.uint8)
            pal = np.frombuffer(blob[clut:clut+1024], dtype=np.uint8).reshape(256,3+1)[:, :3].astype(np.float32)
            n += 1
            for iv, idx in (('lin', src.reshape(h,w)), ('gs', gsdec.unswizzle8(src, w, h).reshape(h,w))):
                for pv, p in (('id', pal), ('swz', pswz(pal))):
                    d = np.abs(p[idx] - ref).mean()
                    best.append((d, arc, k, hex(s), iv, pv))
best.sort()
print('candidates', n)
for b in best[:15]: print(round(float(b[0]),2), b[1:])
