import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import build_pl1_plan as bp,apply_pl_translation as apt,compdata_index as cdi,banlz
stage=Path('google_drive/stage.bin');cdpath=Path('google_drive/compdata.bn');ret=Path('srw-z-translation/translations/pl1/PL/sceny');records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'))
items=list(banlz.decompress_all(stage.read_bytes()));rows=apt.extract_all_rows(stage);by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
cd,*_=cdi.load_compdata(cdpath)
def txt(raw,pos):
 z=raw.find(b'\0',pos,0x40)
 if z<0:return None
 try:return raw[pos:z].decode('cp932')
 except:return None
table={}
for n in range(933):
 raw=cd[0x2160+n*176:0x2160+(n+1)*176]
 table[n]={'id':struct.unpack_from('<H',raw)[0],'given':txt(raw,2),'surname':txt(raw,0x17),'alias':txt(raw,0x2e),'char':struct.unpack_from('<H',raw,96)[0],'other':struct.unpack_from('<H',raw,98)[0]}
# Gather entries and target addresses.
entries=[]
for md in sorted(ret.glob('*.md')):
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes:
  for e in sc['entries']:
   r=by[sc['record']][e['element']-1]
   entries.append((md,sc,e,r))
targets={(r['rec'],r['off']) for _,_,_,r in entries}
links=collections.defaultdict(list)
for rec in {r['rec'] for r in rows}:
 b=bytes(items[rec][1]);offs={r['off'] for r in by[rec] if (rec,r['off']) in targets}
 for p in range(4,len(b)-4,4):
  off=struct.unpack_from('<I',b,p)[0]-apt.STAGE_BASE
  if off not in offs:continue
  sid=struct.unpack_from('<I',b,p-4)[0]
  links[(rec,off)].append((p,sid))
print('entries',len(entries),'targets',len(targets),'linked',len(links))
stats=collections.Counter();by_speaker=collections.defaultdict(collections.Counter);bad=[]
for md,sc,e,r in entries:
 sp,body=apt.split_speaker_body(r['text']);ls=links[(r['rec'],r['off'])];sids={sid for p,sid in ls};ts={sid:table.get(sid) for sid in sids}
 key=(sp,e.get('label') or '')
 stats['entries']+=1;by_speaker[key]['entries']+=1
 if not ls:stats['no_link']+=1;by_speaker[key]['no_link']+=1;bad.append(('no_link',md.name,sc['scene'],e['element'],r['rec'],r['off'],sp));continue
 if len(sids)!=1:stats['conflicting_ids']+=1;by_speaker[key]['conflicting_ids']+=1;bad.append(('conflict',md.name,sc['scene'],e['element'],r['rec'],r['off'],sp,sids));continue
 sid=next(iter(sids));t=ts[sid];stats['one_id']+=1;by_speaker[key]['one_id']+=1
 if t is None:stats['bad_id']+=1;by_speaker[key]['bad_id']+=1;bad.append(('bad_id',md.name,sc['scene'],e['element'],r['rec'],r['off'],sp,sid));continue
 names={t['given'],t['surname'],t['alias']}
 if sp in names:stats['name_match']+=1;by_speaker[key]['name_match']+=1
 elif sp=='$n':stats['dynamic_n']+=1;by_speaker[key]['dynamic_n']+=1
 elif sp=='？？？':stats['unknown_marker']+=1;by_speaker[key]['unknown_marker']+=1
 else:stats['name_mismatch']+=1;by_speaker[key]['name_mismatch']+=1;bad.append(('name_mismatch',md.name,sc['scene'],e['element'],r['rec'],r['off'],sp,sid,t))
 stats['char_'+('unknown' if t['char']==65535 else 'known')]+=1
print('stats',stats)
print('bad count',len(bad));print('bad first',bad[:40])
print('\nselected speakers:')
for k,v in sorted(by_speaker.items(),key=lambda kv:(-kv[1]['entries'],kv[0])):
 if k[0] in ['サラ','レイ','？？？','$n','デュランダル','ゲラバ','ブレーカー'] or v['name_mismatch'] or v['no_link'] or v['conflicting_ids']:
  print(k,dict(v))
# Print known alias examples with table data
print('\nalias examples')
for md,sc,e,r in entries:
 if e.get('speaker') in ['サラ','レイ','？？？','$n'] and e.get('pl'):
  ls=links[(r['rec'],r['off'])];sids={sid for p,sid in ls}
  print(md.name,sc['scene'],e['element'],r['rec'],r['off'],e['speaker'],sids,[table.get(sid) for sid in sids])
  if sum(1 for x in entries if x[2].get('speaker')==e['speaker'])>100:pass
  # limit via separate counter outside not needed
  if len([1 for x in entries[:entries.index((md,sc,e,r))+1] if x[2].get('speaker')==e['speaker']])>=5:break
