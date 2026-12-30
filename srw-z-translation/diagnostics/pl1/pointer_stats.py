import sys,struct,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools');import apply_pl_translation as apt,banlz
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()));rows=apt.extract_all_rows(Path('google_drive/stage.bin'));BASE=apt.STAGE_BASE
c=collections.Counter();examples={};multi=0
for row in rows:
 buf=bytes(items[row['rec']][1]);needle=struct.pack('<I',BASE+row['off']);ps=[];st=0
 while True:
  p=buf.find(needle,st)
  if p<0:break
  if p>=16 and p%4==0:
   w=struct.unpack_from('<4I',buf,p-16);ps.append(w);c[w[2]]+=1;examples.setdefault(w[2],(row['rec'],row['off'],row['text'][:50],w))
  st=p+1
 if len(ps)>1:multi+=1
print('command third word counts',c,'multi rows',multi)
for k,v in examples.items():print(k,v)
