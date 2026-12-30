import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz
from pl1_resolver import load_speaker_table,load_characters,NameDictionary,_variants,_base_name,PLACEHOLDERS
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()))
links=json.load(open('/tmp/command-stream-links-v5.json'));summary=json.load(open('/tmp/command-stream-summary-v5.json'))
T=load_speaker_table(Path('google_drive/compdata.bn'));C=load_characters(Path('google_drive/MtVZknPt.bin'));D=NameDictionary(Path('srw-z-translation/translations/pl1/PL/widoki/00_postacie.md'))
# Map each command position to its segment.
posseg={}
for s in summary:
 for seg in s['segments']:
  for p in range(seg['start'],seg['end']+1,32):posseg[(s['rec'],p)]=seg
stats=collections.Counter();tails=collections.Counter();ops=collections.Counter();byid=collections.defaultdict(list);conf=[];multi=[]
for key,ls in links.items():
 rec,off=map(int,key.split(':'));b=bytes(items[rec][1]);ids={x[4] for x in ls}
 if len(ls)>1:multi.append((rec,off,ls))
 if len(ids)>1:conf.append((rec,off,ls))
 for p,op,ctx,var,sid in ls:
  w=struct.unpack_from('<8I',b,p);ops[op]+=1;tails[(op,tuple(w[5:]))]+=1;byid[sid].append((rec,off,p,op,ctx,var))
  stats['links']+=1
print('stats',stats,'ops',ops)
print('multi',len(multi),'conf',len(conf))
print('conf details')
for rec,off,ls in conf[:50]:print(rec,hex(off),[(hex(x[0]),x[1:5]) for x in ls])
print('multi details')
for rec,off,ls in multi[:25]:print(rec,hex(off),[(hex(x[0]),x[1:5]) for x in ls])
print('tail patterns')
for (op,tail),n in tails.most_common(35):print(op,n,tuple(hex(x) for x in tail))
# Check row order within each segment for linked targets.
for s in summary:
 for seg in s['segments']:
  ls=seg['links'];offs=[x[5] for x in ls]
  if len(offs)>1:
   back=sum(b<a for a,b in zip(offs,offs[1:]))
   if back:stats['segments_with_backward_links']+=1
print('order stats',stats)
