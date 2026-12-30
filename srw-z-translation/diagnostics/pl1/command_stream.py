import sys,struct,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()));rows=apt.extract_all_rows(Path('google_drive/stage.bin'));by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
starts={1:0xa90,2:0xf20,3:0x750,4:0x14a0,13:0xc00,185:0x1080}
for rec,start in starts.items():
 b=bytes(items[rec][1]);targets={r['off'] for r in by[rec]};print('\nREC',rec,'start',hex(start))
 counts=collections.Counter()
 for k in range(160):
  p=start+32*k
  if p+32>len(b):break
  w=struct.unpack_from('<8I',b,p);op=w[0];counts[op]+=1
  ptr=w[4];off=ptr-apt.STAGE_BASE if ptr>=apt.STAGE_BASE else -1
  if k<45 or op==1 and off not in targets:
   print(k,hex(p),'op',hex(op),'w',tuple(hex(x) for x in w[1:4]),'ptr',hex(ptr),'off',hex(off),'target',off in targets,'tail',tuple(hex(x) for x in w[5:]))
 print('counts',[(hex(k),v) for k,v in counts.most_common()])
