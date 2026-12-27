import sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm, banlz
a=open(fm.D+'trb.bin','rb').read(); raw=open(fm.D+'trbsize.bin','rb').read()
sz=struct.unpack('<%dI'%(len(raw)//4),raw); pos=0
for k in range(len(sz)):
    if sz[k]==0: continue
    total,flags,i=banlz.parse_header(a,pos); o,end=banlz.decompress_stream(a,i,total); pos=end
    if k!=2: continue
    blob=bytes(o); break
for s,pc in fm.tim2_pics(blob):
    if pc['img_type']==5 and pc['w']==512 and pc['h']==256:
        print('hdr',pc['hdr'],'clut_sz',pc['clut_sz'],'img_sz',pc['img_sz'],'clut_type',pc['clut_type'])
        w,h=512,256
        p=pc['off']
        img_off=p+pc['hdr']; clut_off=img_off+pc['img_sz']
        idx=np.frombuffer(blob[img_off:img_off+w*h],dtype=np.uint8).reshape(h,w)
        pal=np.frombuffer(blob[clut_off:clut_off+1024],dtype=np.uint8).reshape(256,4).copy(); pal[:,3]=255
        Image.fromarray(pal[idx]).save('/tmp/tex/alt8.png'); print('saved'); break
