import sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm, banlz, gsdec
a=open(fm.D+'trb.bin','rb').read(); raw=open(fm.D+'trbsize.bin','rb').read()
sz=struct.unpack('<%dI'%(len(raw)//4),raw); pos=0
for k in range(len(sz)):
    if sz[k]==0: continue
    total,flags,i=banlz.parse_header(a,pos); o,end=banlz.decompress_stream(a,i,total); pos=end
    if k!=78: continue
    blob=bytes(o); break
for s,pc in fm.tim2_pics(blob):
    if pc['img_type']==5 and pc['w']==512 and pc['h']==256 and pc['clut_sz']==1024: break
w,h=512,256; img=pc['off']+pc['hdr']; clut=img+pc['img_sz']
src=np.frombuffer(blob[img:img+w*h],dtype=np.uint8)
pal=np.frombuffer(blob[clut:clut+1024],dtype=np.uint8).reshape(256,4)[:,:3].copy()
def pswz(p):
    q=p.copy()
    for b in range(0,256,32): q[b+8:b+16]=p[b+16:b+24]; q[b+16:b+24]=p[b+8:b+16]
    return q
outs=[]
for iv,idx in (('lin',src.reshape(h,w)),('gs',gsdec.unswizzle8(src,w,h).reshape(h,w))):
    for pv,p in (('id',pal),('swz',pswz(pal))):
        outs.append(p[idx])
top=np.concatenate(outs[:2],axis=0)
Image.fromarray(top).save('/tmp/tex/v_top.png')
Image.fromarray(np.concatenate(outs[2:],axis=0)).save('/tmp/tex/v_bot.png')
print('ok', pc['hdr'], pc['img_sz'])
