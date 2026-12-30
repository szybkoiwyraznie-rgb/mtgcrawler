import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
from pl1_resolver import load_speaker_table,_variants
raw=Path('google_drive/stage.bin').read_bytes();items=list(banlz.decompress_all(raw));rows=apt.extract_all_rows(Path('google_drive/stage.bin'))
by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'));T=load_speaker_table(Path('google_drive/compdata.bn'))
entries=[]
for md in sorted(Path('srw-z-translation/translations/pl1/PL/sceny').glob('*.md')):
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes:
  for e in sc['entries']:
   r=by[sc['record']][e['element']-1];entries.append((md.name,sc,e,r))
target_pl={(r['rec'],r['off']) for _,_,_,r in entries}

def scan(targets):
 links=collections.defaultdict(list);rejected=collections.Counter()
 for rec in {r for r,o in targets}:
  b=bytes(items[rec][1]);offs={o for rr,o in targets if rr==rec}
  for p in range(16,len(b)-16,4):
   off=u32(b,p)-apt.STAGE_BASE if False else struct.unpack_from('<I',b,p)[0]-apt.STAGE_BASE
   if off not in offs:continue
   start=p-16;w=struct.unpack_from('<8I',b,start)
   # Dialogue-shaped command, not an arbitrary preceding word.
   if w[0]>=0x1000:rejected['opcode']+=1;continue
   if w[1]>=0x1000:rejected['context']+=1;continue
   if w[2]>32:rejected['variant']+=1;continue
   if w[3]>=933:rejected['id']+=1;continue
   links[(rec,off)].append((start,w[0],w[1],w[2],w[3],w))
 return links,rejected
all_links,rej=scan(target_pl)
print('links',sum(map(len,all_links.values())),'rows',len(all_links),'PL1 rows',len(target_pl&set(all_links)),'entries',sum((r['rec'],r['off']) in all_links for _,_,_,r in entries),'rejected',rej)
print('multi rows',sum(len(v)>1 for v in all_links.values()),'conflicting IDs',sum(len({x[4] for x in v})>1 for v in all_links.values()))
# classify each entry by IDs and visible/table name
stats=collections.Counter();bad=[];idgroups=collections.Counter()
for md,sc,e,r in entries:
 visible,body=apt.split_speaker_body(r['text']);ls=all_links.get((r['rec'],r['off']),[]);ids={x[4] for x in ls};idgroups[tuple(sorted(ids))]+=1
 if not ls:stats['no_link']+=1;bad.append(('no_link',md,sc,e,r,visible,[]));continue
 if len(ids)>1:stats['multi_id']+=1
 if len(ls)>1:stats['multi_links']+=1
 badids={i for i in ids if i not in T}
 if badids:stats['bad_id']+=1;bad.append(('bad_id',md,sc,e,r,visible,badids));continue
 nameok=False
 for i in ids:
  t=T[i];variants=set()
  for k in ('given','surname','alias'):variants.update(_variants(t[k]))
  if visible in variants:nameok=True
 if visible=='$n':stats['dynamic_n']+=1
 elif visible=='？？？':stats['unknown']+=1
 elif nameok:stats['name_match']+=1
 else:stats['name_mismatch']+=1;bad.append(('name_mismatch',md,sc,e,r,visible,ids))
 stats['entries']+=1
print('stats',stats)
print('id groups top',idgroups.most_common(20))
print('bad count',len(bad))
for x in bad[:40]:print(x[0],x[1],x[2]['scene'],x[3]['element'],x[4]['rec'],hex(x[4]['off']),x[5],x[6])
json.dump({f'{rec}:{off}':[(p,op,ctx,var,sid) for p,op,ctx,var,sid,w in v] for (rec,off),v in all_links.items()},open('/tmp/structural-links.json','w'),ensure_ascii=False,indent=2)
