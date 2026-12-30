import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
raw=Path('google_drive/stage.bin').read_bytes();items=list(banlz.decompress_all(raw));rows=apt.extract_all_rows(Path('google_drive/stage.bin'))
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
target_pl={(r['rec'],r['off']) for _,_,_,r in entries}

def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def parse_record(rec):
 b=bytes(items[rec][1]);targets={r['off'] for r in by[rec]};markers=[]
 for p in range(0,len(b)-0x50,4):
  if u32(b,p)!=0x4b or any(u32(b,p+4*i)!=0 for i in range(1,8)):continue
  q=p+32;w=struct.unpack_from('<8I',b,q);off=w[4]-apt.STAGE_BASE
  if w[3]<933 and off in targets and w[2]<=32 and w[0]<0x1000:markers.append(p)
 if not markers:return [],[],('no_marker',None),collections.Counter()
 start=min(markers);links=[];ops=collections.Counter();stop=None
 for k in range((len(b)-start)//32):
  p=start+32*k;w=struct.unpack_from('<8I',b,p);op=w[0];ops[op]+=1
  if op>=apt.STAGE_BASE:
   stop=('ram_pointer',p,op);break
  if op>0x1000:
   stop=('large_opcode',p,op);break
  off=w[4]-apt.STAGE_BASE
  if off in targets and w[3]<933 and w[2]<=32:
   links.append((p,w[0],w[3],off,w))
 else:stop=('end',start+32*((len(b)-start)//32),None)
 return start,links,stop,ops
all_links=collections.defaultdict(list);summary=[]
for rec in range(min(205,len(items))):
 if items[rec][1] is None:continue
 start,links,stop,ops=parse_record(rec);summary.append((rec,start,len(links),stop,ops))
 for p,op,sid,off,w in links:all_links[(rec,off)].append((p,op,sid))
print('records parsed',sum(x[1] is not None for x in summary),'no marker',[(x[0]) for x in summary if x[1] is None])
print('links',sum(x[2] for x in summary),'unique rows',len(all_links),'PL1 rows linked',len(target_pl&set(all_links)),'of',len(target_pl),'entries linked',sum((r['rec'],r['off']) in all_links for _,_,_,r in entries))
print('multi rows',sum(len(v)>1 for v in all_links.values()),'conflicting IDs',sum(len({x[2] for x in v})>1 for v in all_links.values()))
print('stop',collections.Counter(x[3][0] for x in summary))
print('samples',[(r,hex(s) if s is not None else None,n,stop[0],hex(stop[1]) if stop[1] is not None else None) for r,s,n,stop,ops in summary[:15]])
missing=[x for x in entries if (x[3]['rec'],x[3]['off']) not in all_links]
print('missing entries',len(missing))
for md,sc,e,r in missing[:30]:print(md,sc['scene'],e['element'],r['rec'],hex(r['off']),apt.split_speaker_body(r['text'])[0])
json.dump({f'{rec}:{off}':v for (rec,off),v in all_links.items()},open('/tmp/command-stream-links-v2.json','w'),ensure_ascii=False,indent=2)
json.dump([{'rec':r,'start':s,'links':n,'stop':stop,'ops':{str(k):v for k,v in ops.items()}} for r,s,n,stop,ops in summary],open('/tmp/command-stream-summary-v2.json','w'),ensure_ascii=False,indent=2)
