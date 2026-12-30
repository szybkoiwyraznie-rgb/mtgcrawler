import sys,struct,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools');import apply_pl_translation as apt,banlz,compdata_index as cdi
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()));rows=apt.extract_all_rows(Path('google_drive/stage.bin'));BASE=apt.STAGE_BASE
cd,*_=cdi.load_compdata(Path('google_drive/compdata.bn'));ids={struct.unpack_from('<H',cd,0x2160+n*0xb0)[0] for n in range(933)}
c=collections.Counter();examples={};multi=0;dialog=0;valid=0
for row in rows:
 sp,body=apt.split_speaker_body(row['text'])
 if not body.startswith(('「','（')):continue
 dialog+=1;buf=bytes(items[row['rec']][1]);needle=struct.pack('<I',BASE+row['off']);ps=[];st=0
 while True:
  p=buf.find(needle,st)
  if p<0:break
  if p>=16 and p%4==0:
   w=struct.unpack_from('<4I',buf,p-16);ps.append(w);c[w[2]]+=1;examples.setdefault(w[2],(row['rec'],row['off'],sp,w,w[3] in ids))
   if w[3] in ids:valid+=1
  st=p+1
 if len(ps)>1:multi+=1
print('dialog rows',dialog,'multi pointer rows',multi,'third-word counts',c,'valid last-id pointers',valid)
for k,v in sorted(examples.items(),key=lambda x:str(x[0])):
 if k in [0,1,2,3,4,5,6,8,12,16,32] or k not in c:print(k,v)
