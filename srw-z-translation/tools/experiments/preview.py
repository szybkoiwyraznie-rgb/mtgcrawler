import sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm, banlz
def first_recs(arc, sf, n):
    a = open(fm.D+arc,'rb').read(); raw=open(fm.D+sf,'rb').read()
    sz = struct.unpack('<%dI'%(len(raw)//4), raw); pos=0; out=[]
    for k in range(len(sz)):
        if sz[k]==0: continue
        total, flags, i = banlz.parse_header(a,pos)
        o,end = banlz.decompress_stream(a,i,total); pos=end
        out.append((k,bytes(o)))
        if len(out)>=n: break
    return out
shown=0
for arc,sf in [('trb.bin','trbsize.bin')]:
    for k,blob in first_recs(arc,sf,60):
        for s,pc in fm.tim2_pics(blob):
            if pc['img_type']==5 and pc['clut_sz']==1024 and shown<3 and pc['w']==512 and pc['h']==256:
                w,h=pc['w'],pc['h']
                idx=np.frombuffer(blob[pc['img_off']:pc['img_off']+w*h],dtype=np.uint8).reshape(h,w)
                pal=np.frombuffer(blob[pc['clut_off']:pc['clut_off']+1024],dtype=np.uint8).reshape(256,4)
                img=pal[idx]; img=img.copy(); img[...,3]=255
                Image.fromarray(img).save('/tmp/tex/t8_%d_%d.png'%(k,shown)); print('saved',k,hex(s),flush=True); shown+=1
# 4-bit sample
for k,blob in first_recs('trb.bin','trbsize.bin',60):
    done=False
    for s,pc in fm.tim2_pics(blob):
        if pc['img_type']==4 and pc['w']==512 and pc['h']==256 and pc['clut_sz']>=64:
            w,h=512,256
            by=np.frombuffer(blob[pc['img_off']:pc['img_off']+w*h//2],dtype=np.uint8)
            idx=np.stack([by&0xF,by>>4],-1).reshape(h,w)
            pal=np.frombuffer(blob[pc['clut_off']:pc['clut_off']+64],dtype=np.uint8).reshape(16,4).copy(); pal[:,3]=255
            Image.fromarray(pal[idx]).save('/tmp/tex/t4_%d.png'%k); print('saved4',k,flush=True); done=True; break
    if done: break
