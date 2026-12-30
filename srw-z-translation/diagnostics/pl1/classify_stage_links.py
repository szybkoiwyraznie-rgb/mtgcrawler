import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,build_pl1_plan as bp
from pl1_resolver import load_speaker_table,_variants,_owner_forms
stage=Path('google_drive/stage.bin');rows=apt.extract_all_rows(stage);by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'));T=load_speaker_table(Path('google_drive/compdata.bn'))
links=json.load(open('/tmp/pl1-links-signature.json'))
groups=collections.defaultdict(collections.Counter);examples=collections.defaultdict(list);row_status=collections.Counter()
for md in sorted(Path('srw-z-translation/translations/pl1/PL/sceny').glob('*.md')):
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes:
  for e in sc['entries']:
   r=by[sc['record']][e['element']-1];visible,body=apt.split_speaker_body(r['text']);ls=links.get(f"{r['rec']}:{r['off']}",[])
   rowgroups=[]
   for l in ls:
    sid=l['id'];t=T.get(sid);variants=set()
    if t:
     for k in ('given','surname','alias'):variants.update(_variants(t[k]))
    if not t:cat='bad_id'
    elif visible in variants:cat='name_match'
    elif visible=='$n':cat='dynamic_n'
    elif visible=='？？？':cat='unknown'
    else:cat='name_mismatch'
    sig=(l['pre16'],l['pre12'],l['pre8'],l['post4'],l['post8'],l['post12'],cat)
    groups[sig][visible]+=1
    if len(examples[sig])<2:examples[sig].append((md.name,sc['scene'],e['element'],r['rec'],r['off'],visible,sid,t))
    rowgroups.append((sig,cat,sid))
   cats={x[1] for x in rowgroups}
   row_status[tuple(sorted(cats))]+=1
print('ROW CATS',row_status)
print('GROUPS')
for sig,count in sorted(groups.items(),key=lambda kv:(-sum(kv[1].values()),kv[0])):
 n=sum(count.values())
 if n>=1:
  print(n,sig,'top names',count.most_common(4))
  if sig[-1] in ('name_match','name_mismatch','bad_id') or n<20:print('  ex',examples[sig])
