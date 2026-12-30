import sys,struct,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()))
rows=apt.extract_all_rows(Path('google_drive/stage.bin')); by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'))
for mdname in ['02-prolog-setsuko.md']:
 md=Path('srw-z-translation/translations/pl1/PL/sceny')/mdname
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes[:3]:
  print('SCENE',sc['scene'],'REC',sc['record'],'rows',len(by[sc['record']]))
  for e in sc['entries'][:12]:
   r=by[sc['record']][e['element']-1];b=bytes(items[r['rec']][1]);off=r['off'];target=struct.pack('<I',apt.STAGE_BASE+off)
   ps=[];i=0
   while True:
    p=b.find(target,i)
    if p<0:break
    if p%4==0:ps.append(p)
    i=p+1
   print('el',e['element'],'off',off,'slot',r['slot'],'sp',apt.split_speaker_body(r['text'])[0],'ptrs',[hex(p) for p in ps])
   for p in ps:
    lo=max(0,p-32);hi=min(len(b),p+36)
    print('  words',[(hex(x),hex(struct.unpack_from('<I',b,x)[0])) for x in range(lo,hi,4) if x+4<=len(b)])
    print('  bytes',b[lo:hi].hex(' '))
