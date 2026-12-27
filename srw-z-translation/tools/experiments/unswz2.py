import sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm, banlz
import gsdec
a=open(fm.D+'trb.bin','rb').read(); raw=open(fm.D+'trbsize.bin','rb').read()
sz=struct.unpack('<%dI'%(len(raw)//4),raw); pos=0
for k in range(len(sz)):
    if sz[k]==0: continue
    total,flags,i=banlz.parse_header(a,pos); o,end=banlz.decompress_stream(a,i,total); pos=end
    if k==2: blob=bytes(o); break
for s,pc in fm.tim2_pics(blob):
    if pc['img_type']==5 and pc['w']==512 and pc['h']==256: break
w,h=512,256; p=pc['off']; img=p+pc['hdr']; clut=img+pc['img_sz']
src=np.frombuffer(blob[img:img+w*h],dtype=np.uint8)
idx=np.asarray(gsdec.unswizzle8(src,w,h),dtype=np.uint8).reshape(h,w)
pal=np.frombuffer(blob[clut:clut+1024],dtype=np.uint8).reshape(256,4).copy(); pal[:,3]=255
Image.fromarray(pal[idx]).save('/tmp/tex/unswz8b.png'); print('ok')
