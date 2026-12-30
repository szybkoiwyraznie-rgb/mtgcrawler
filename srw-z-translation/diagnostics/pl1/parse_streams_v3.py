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
 b=bytes(items[rec][1]);targets={r['off'] for r in by[rec]};links=[];segments=[];covered=set();p=0
 while p+0x50<len(b):
  # Find the next plausible command-group marker not already in a segment.
  while p+0x50<len(b):
   if u32(b,p)==0x4b and all(u32(b,p+4*i)==0 for i in range(1,8)) and p not in covered:
    q=p+32;w=struct.unpack_from('<8I',b,q);off=w[4]-apt.STAGE_BASE
    if w[3]<933 and off in targets and w[0]<0x1000:break
   p+=4
  else:break
  start=p;seglinks=[];ops=collections.Counter();stop=None;k=0
  while start+32*k+32<=len(b):
   q=start+32*k;w=struct.unpack_from('<8I',b,q);op=w[0];ops[op]+=1;covered.add(q)
   if op>=apt.STAGE_BASE or op>0x1000:
    stop=('transition',q,op);break
   off=w[4]-apt.STAGE_BASE
   if off in targets and w[3]<933 and w[2]<=32:
    seglinks.append((q,op,w[3],off,w))
   k+=1
  else:stop=('end',len(b),None)
  segments.append((start,stop,len(seglinks),ops));links.extend(seglinks)
  p=(stop[1]+32) if stop[1] is not None else len(b)
 return links,segments
all_links=collections.defaultdict(list);summary=[]
for rec in range(min(205,len(items))):
 if items[rec][1] is None:continue
 links,segments=parse_record(rec);summary.append((rec,segments))
 for p,op,sid,off,w in links:all_links[(rec,off)].append((p,op,sid))
print('records',len(summary),'segments',sum(len(x[1]) for x in summary),'links',sum(len(x[1]) for x in []))
print('links',sum(len(v) for v in all_links.values()),'unique rows',len(all_links),'PL1 rows linked',len(target_pl&set(all_links)),'of',len(target_pl),'entries linked',sum((r['rec'],r['off']) in all_links for _,_,_,r in entries))
print('multi rows',sum(len(v)>1 for v in all_links.values()),'conflicting IDs',sum(len({x[2] for x in v})>1 for v in all_links.values()))
print('segments/record',collections.Counter(len(x[1]) for x in summary))
print('stop',collections.Counter(seg[1][0] for x in summary for seg in x[1]))
print('samples',[(r,[(hex(s),n,stop[0],hex(stop[1]) if stop[1] is not None else None) for s,stop,n,ops in segs[:5]]) for r,segs in summary[:8]])
missing=[x for x in entries if (x[3]['rec'],x[3]['off']) not in all_links]
print('missing entries',len(missing))
for md,sc,e,r in missing[:30]:print(md,sc['scene'],e['element'],r['rec'],hex(r['off']),apt.split_speaker_body(r['text'])[0])
json.dump({f'{rec}:{off}':v for (rec,off),v in all_links.items()},open('/tmp/command-stream-links-v3.json','w'),ensure_ascii=False,indent=2)
json.dump([{'rec':r,'segments':[{'start':s,'stop':stop,'links':n,'ops':{str(k):v for k,v in ops.items()}} for s,stop,n,ops in segs]} for r,segs in summary],open('/tmp/command-stream-summary-v3.json','w'),ensure_ascii=False,indent=2)
