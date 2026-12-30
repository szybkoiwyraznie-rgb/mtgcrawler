import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz
from pl1_resolver import load_speaker_table,_variants
raw=Path('google_drive/stage.bin').read_bytes();items=list(banlz.decompress_all(raw));rows=apt.extract_all_rows(Path('google_drive/stage.bin'));T=load_speaker_table(Path('google_drive/compdata.bn'))
by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
links=collections.defaultdict(list);rej=collections.Counter()
for rec in by:
 b=bytes(items[rec][1]);targets={r['off'] for r in by[rec]}
 for p in range(16,len(b)-16,4):
  off=struct.unpack_from('<I',b,p)[0]-apt.STAGE_BASE
  if off not in targets:continue
  start=p-16;w=struct.unpack_from('<8I',b,start)
  if w[0]>=0x1000 or w[1]>=0x1000 or w[2]>32 or w[3]>=933:
   rej['filtered']+=1;continue
  links[(rec,off)].append((start,w[0],w[1],w[2],w[3]))
stats=collections.Counter();bad=[];multi=collections.Counter()
for r in rows:
 key=(r['rec'],r['off']);ls=links.get(key,[]);visible,body=apt.split_speaker_body(r['text']);ids={x[4] for x in ls}
 stats['rows']+=1
 if not ls:stats['no_link']+=1;continue
 stats['linked']+=1;stats['links']+=len(ls)
 if len(ls)>1:stats['multi_links']+=1
 if len(ids)>1:stats['multi_ids']+=1
 if any(i not in T for i in ids):stats['bad_id']+=1;continue
 nameok=False
 for i in ids:
  t=T[i];variants=set()
  for k in ('given','surname','alias'):variants.update(_variants(t[k]))
  if visible in variants:nameok=True
 if visible=='$n':stats['dynamic_n']+=1
 elif visible=='？？？':stats['unknown']+=1
 elif not visible:stats['empty_speaker']+=1
 elif nameok:stats['name_match']+=1
 else:
  stats['name_mismatch']+=1
  if len(bad)<50:bad.append((r['rec'],r['off'],visible,ids,body[:100]))
print('stats',stats,'rejected',rej)
print('bad samples',bad)
print('multi rows',sum(len(v)>1 for v in links.values()),'conflicting IDs',sum(len({x[4] for x in v})>1 for v in links.values()))
print('no link dialogue-shaped samples',[(r['rec'],r['off'],apt.split_speaker_body(r['text'])[0],r['text'][:80]) for r in rows if (r['rec'],r['off']) not in links and '\n' in r['text']][:30])
json.dump({f'{rec}:{off}':v for (rec,off),v in links.items()},open('/tmp/all-structural-links.json','w'),ensure_ascii=False)
