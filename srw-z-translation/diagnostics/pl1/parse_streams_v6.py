import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
raw=Path('google_drive/stage.bin').read_bytes();items=list(banlz.decompress_all(raw));rows=apt.extract_all_rows(Path('google_drive/stage.bin'))
by=collections.defaultdict(list)
for r in rows:by[r['rec']].append(r)
for v in by.values():v.sort(key=lambda r:r['off'])
records=bp.scene_records(Path('srw-z-translation/docs/CHRONOLOGIA_Z.md'));entries=[]
for md in sorted(Path('srw-z-translation/translations/pl1/PL/sceny').glob('*.md')):
 scenes,q=bp.parse_and_inherit(md,records)
 for sc in scenes:
  for e in sc['entries']:
   r=by[sc['record']][e['element']-1];entries.append((md.name,sc,e,r))
plrows={(r['rec'],r['off']) for _,_,_,r in entries}
# A command record has four small header/context words.  The first word is
# the opcode; pointer tables start with an absolute STAGE pointer instead.
def command_shape(w):
 # Opcode is small; later parameter words may be large offsets.  Absolute
 # STAGE pointers in the first four words indicate a pointer table instead.
 if not any(w) or w[0]>0x1000:return False
 return not any(apt.STAGE_BASE<=x<apt.STAGE_BASE+0x100000 for x in w[1:4])
def dialogue_shape(w):
 # These opcodes were observed in actual dialogue command records.  Keep
 # the other small opcodes in the stream so they do not terminate it.
 return w[0] in {0,1,2,6,7,10,11} and w[2]<=32 and w[3]<933

def parse_record(rec,targets):
 b=bytes(items[rec][1]);target_offsets={off for rr,off in targets if rr==rec}
 markers=[]
 for p in range(0,len(b)-31,4):
  w=struct.unpack_from('<8I',b,p)
  if w[0]==0x4b and not any(w[1:]):markers.append(p)
 covered=set();covered_ranges=[];segments=[];links=collections.defaultdict(list)
 for marker in markers:
  if any(start<=marker<=end for start,end in covered_ranges):continue
  p=marker;seg=[];seglinks=[]
  while p+32<=len(b) and p not in covered:
   w=struct.unpack_from('<8I',b,p)
   if not command_shape(w):break
   covered.add(p);seg.append(p)
   if dialogue_shape(w):
    off=w[4]-apt.STAGE_BASE
    if off in target_offsets:
     link=(p,w[0],w[1],w[2],w[3],off)
     seglinks.append(link);links[off].append(link)
   p+=32
  if seg:
   covered_ranges.append((seg[0],seg[-1]))
   segments.append({'start':seg[0],'end':seg[-1],'count':len(seg),'links':seglinks})
 return links,segments,markers,covered
all_links=collections.defaultdict(list);summaries=[];marker_counts=[]
for rec in range(len(items)):
 if items[rec][1] is None:continue
 links,segments,markers,covered=parse_record(rec,plrows)
 marker_counts.append((rec,len(markers),len(segments),len(covered)))
 summaries.append((rec,segments))
 for off,ls in links.items():
  for x in ls:all_links[(rec,off)].append(x)
print('records',len(summaries),'markers',sum(x[1] for x in marker_counts),'segments',sum(len(x[1]) for x in summaries))
print('links',sum(len(v) for v in all_links.values()),'unique rows',len(all_links),'PL1 rows',len(plrows&set(all_links)),'of',len(plrows),'entries linked',sum((r['rec'],r['off']) in all_links for _,_,_,r in entries))
print('multi rows',sum(len(v)>1 for v in all_links.values()),'conflicting IDs',sum(len({x[4] for x in v})>1 for v in all_links.values()))
print('segments/record',collections.Counter(len(x[1]) for x in summaries))
print('segment lengths',collections.Counter(seg['count'] for _,segs in summaries for seg in segs).most_common(20))
print('marker records without segments',[x for x in marker_counts if x[1] and not x[2]][:30])
print('samples',[(r,[(hex(s['start']),hex(s['end']),s['count'],len(s['links'])) for s in segs[:8]]) for r,segs in summaries if r in [0,1,2,3,4,13,185]])
missing=[x for x in entries if (x[3]['rec'],x[3]['off']) not in all_links]
print('missing entries',len(missing))
for md,sc,e,r in missing[:30]:print(md,sc['scene'],e['element'],r['rec'],hex(r['off']),apt.split_speaker_body(r['text'])[0])
# Compact diagnostic artifacts; these are not accepted resolver output.
json.dump({f'{rec}:{off}':[list(x[:5]) for x in v] for (rec,off),v in all_links.items()},open('/tmp/command-stream-links-v6.json','w'),ensure_ascii=False)
json.dump([{'rec':r,'segments':[{'start':s['start'],'end':s['end'],'count':s['count'],'links':[list(x[:5]) for x in s['links']]} for s in segs]} for r,segs in summaries],open('/tmp/command-stream-summary-v6.json','w'),ensure_ascii=False)
