import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
from pl1_resolver import load_speaker_table,load_characters
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()));rows=apt.extract_all_rows(Path('google_drive/stage.bin'));by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'));entries=[]
for md in sorted(Path('srw-z-translation/translations/pl1/PL/sceny').glob('*.md')):
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes:
  for e in sc['entries']:
   r=by[sc['record']][e['element']-1];entries.append((md.name,sc,e,r))
lookup={(r['rec'],r['off']):(md,sc,e,r) for md,sc,e,r in entries}
links=json.load(open('/tmp/command-stream-links-v5.json'));T=load_speaker_table(Path('google_drive/compdata.bn'));C=load_characters(Path('google_drive/MtVZknPt.bin'))
conf=[]
for key,ls in links.items():
 rec,off=map(int,key.split(':'));ids={x[4] for x in ls}
 if len(ids)>1:conf.append((rec,off,ls))
print('conflicts',len(conf))
for rec,off,ls in conf:
 x=lookup.get((rec,off));print('\n',rec,hex(off),'entry',None if not x else (x[0],x[1]['scene'],x[2]['element']),'text',repr(x[3]['text'][:180]) if x else None)
 for p,op,ctx,var,sid in ls:
  t=T.get(sid);c=C[t['char_index']] if t and t['char_index']<len(C) else None
  print(' ',hex(p),'op/ctx/var/id',op,ctx,var,sid,'table',t,'zkn',None if not c else (c['owner'],c['alias']))
