import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
stage=Path('google_drive/stage.bin');items=list(banlz.decompress_all(stage.read_bytes()));rows=apt.extract_all_rows(stage)
by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'))
entries=[]
for md in sorted(Path('srw-z-translation/translations/pl1/PL/sceny').glob('*.md')):
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes:
  for e in sc['entries']:
   r=by[sc['record']][e['element']-1];entries.append((md.name,sc,e,r))
target_pl={(r['rec'],r['off']) for _,_,_,r in entries};target_all={(r['rec'],r['off']) for r in rows}

def scan(targets):
 out=collections.defaultdict(list)
 for rec in {r for r,o in targets}:
  b=bytes(items[rec][1]);offs={o for rr,o in targets if rr==rec}
  for p in range(16,len(b)-16,4):
   off=struct.unpack_from('<I',b,p)[0]-apt.STAGE_BASE
   if off not in offs:continue
   w=lambda x:struct.unpack_from('<I',b,x)[0]
   out[(rec,off)].append({'p':p,'pre16':w(p-16),'pre12':w(p-12),'pre8':w(p-8),'id':w(p-4),'post4':w(p+4),'post8':w(p+8),'post12':w(p+12)})
 return out
for label,targets in [('PL1',target_pl),('ALL',target_all)]:
 links=scan(targets);stats=collections.Counter();sigs=collections.Counter();multi=[];bad=[]
 for key,ls in links.items():
  stats['rows']+=1;stats['links']+=len(ls)
  if len(ls)>1:multi.append((key,ls))
  for l in ls:
   full=(l['pre16']==1 and l['pre8']==1 and l['post4']==l['post8']==l['post12']==0)
   sig=(l['pre16'],l['pre8'],l['post4'],l['post8'],l['post12'],full)
   sigs[sig]+=1;stats['full' if full else 'not_full']+=1
   if not full and len(bad)<30:bad.append((key,l))
 print(label,stats,'unique sigs',len(sigs),'multi rows',len(multi))
 print('top sigs',sigs.most_common(25))
 print('bad samples',bad[:10])
 print('multi samples',multi[:5])
 if label=='PL1':
  json.dump({f'{rec}:{off}':ls for (rec,off),ls in links.items()},open('/tmp/pl1-links-signature.json','w'),ensure_ascii=False,indent=2)
