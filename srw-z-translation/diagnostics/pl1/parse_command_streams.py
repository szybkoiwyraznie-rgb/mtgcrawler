import sys,struct,collections,json,hashlib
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
def starts_for(rec,b):
 targets={r['off'] for r in by[rec]};out=[]
 for p in range(0,len(b)-0x50,4):
  if u32(b,p)!=0x4b or any(u32(b,p+4*i)!=0 for i in range(1,8)):continue
  q=p+32
  if u32(b,q)!=1 or u32(b,q+8)!=1:continue
  sid=u32(b,q+12);ptr=u32(b,q+16);off=ptr-apt.STAGE_BASE
  if sid<933 and off in targets:out.append(p)
 return out

def parse_from(rec,b,start):
 targets={r['off'] for r in by[rec]};links=[];ops=collections.Counter();stop=None
 for k in range((len(b)-start)//32):
  p=start+32*k;op=u32(b,p);ops[op]+=1
  # Pointer tables begin with RAM addresses, not small VM opcodes.
  if op>=apt.STAGE_BASE:
   stop=('ram_pointer',p,op);break
  if op==1:
   w=struct.unpack_from('<8I',b,p);off=w[4]-apt.STAGE_BASE
   if off in targets:
    links.append((p,w[3],off,w))
  # Other small opcodes are valid commands; retain grid and continue.
  if op>0x1000:
   stop=('large_opcode',p,op);break
 else:stop=('end',start+32*((len(b)-start)//32),None)
 return links,ops,stop
all_links=collections.defaultdict(list);summary=[];badstarts=[]
for rec in range(min(205,len(items))):
 if items[rec][1] is None:continue
 b=bytes(items[rec][1]);starts=starts_for(rec,b)
 if len(starts)!=1:badstarts.append((rec,starts))
 for start in starts:
  links,ops,stop=parse_from(rec,b,start)
  summary.append((rec,start,len(links),stop,ops))
  for p,sid,off,w in links:all_links[(rec,off)].append((p,sid))
print('records with starts',len(summary),'bad start counts',len(badstarts),badstarts[:30])
print('total starts',len(summary),'links',sum(x[2] for x in summary),'unique rows',len(all_links))
print('PL1 rows linked',len(target_pl & set(all_links)),'of',len(target_pl),'entries',sum((r['rec'],r['off']) in all_links for _,_,_,r in entries))
print('multi rows',sum(len(v)>1 for v in all_links.values()),'conflicting IDs',sum(len({x[1] for x in v})>1 for v in all_links.values()))
print('stop types',collections.Counter(x[3][0] for x in summary))
print('summary first',[(r,hex(s),n,stop[0],hex(stop[1]) if stop[1] is not None else None) for r,s,n,stop,ops in summary[:20]])
missing=[x for x in entries if (x[3]['rec'],x[3]['off']) not in all_links]
print('missing entries',len(missing))
for md,sc,e,r in missing[:20]:print(md,sc['scene'],e['element'],r['rec'],hex(r['off']),apt.split_speaker_body(r['text'])[0])
json.dump({f'{rec}:{off}':v for (rec,off),v in all_links.items()},open('/tmp/command-stream-links.json','w'),ensure_ascii=False,indent=2)
json.dump([{'rec':r,'start':s,'links':n,'stop':stop,'ops':{str(k):v for k,v in ops.items()}} for r,s,n,stop,ops in summary],open('/tmp/command-stream-summary.json','w'),ensure_ascii=False,indent=2)
