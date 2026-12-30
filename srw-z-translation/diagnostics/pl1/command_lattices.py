import sys,struct,collections,json
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz,build_pl1_plan as bp
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()));rows=apt.extract_all_rows(Path('google_drive/stage.bin'))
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
# Actual dialogue-shaped source rows, excluding arbitrary CP932 strings in code.
dialogue={(r['rec'],r['off']) for r in rows if '「' in r['text'] and '\n' in r['text']}
print('pl rows',len(plrows),'dialogue rows',len(dialogue),'pl not dialogue',len(plrows-dialogue))

def candidates(rec,targets):
 b=bytes(items[rec][1]);out=[]
 target_offsets={off for rr,off in targets if rr==rec}
 for p in range(0,len(b)-31,4):
  w=struct.unpack_from('<8I',b,p)
  if w[0]>0x1000 or w[1]>0x1000 or w[2]>32 or w[3]>=933:continue
  ptr=w[4]
  if not (apt.STAGE_BASE<=ptr<apt.STAGE_BASE+len(b)):continue
  off=ptr-apt.STAGE_BASE
  if off not in target_offsets:continue
  out.append((p,w[0],w[1],w[2],w[3],off))
 return out
for label,targets in [('PL1',plrows),('DIALOGUE',dialogue)]:
 print('\nTARGET',label)
 total=set();runrows=set();runinfo=[]
 for rec in sorted({r for r,o in targets}):
  cs=candidates(rec,targets);total|={(rec,x[5]) for x in cs}
  # Group by phase, then consecutive 32-byte positions.
  phases=collections.defaultdict(list)
  for x in cs:phases[x[0]%32].append(x)
  for phase,xs in phases.items():
   xs.sort();run=[]
   for x in xs+[(None,)*6]:
    if run and (x[0] is None or x[0]-run[-1][0]!=32):
     if len(run)>=3:
      runinfo.append((rec,phase,len(run),run[0][0],run[-1][0],{(rec,y[5]) for y in run}))
      runrows|={(rec,y[5]) for y in run}
     run=[]
    if x[0] is not None:run.append(x)
  if rec in [0,1,3,13,185]:
   print(' rec',rec,'candidates',len(cs),'phases',collections.Counter(x[0]%32 for x in cs))
 print('linked unique',len(total),'of',len(targets),'run covered',len(runrows),'runs',len(runinfo))
 print('run lengths',collections.Counter(x[2] for x in runinfo).most_common(20))
 print('top runs',[(r,hex(ph),n,hex(a),hex(z),len(keys&plrows)) for r,ph,n,a,z,keys in sorted(runinfo,key=lambda x:-x[2])[:20]])
 print('PL1 covered by runs',len(plrows&runrows),'of',len(plrows))
 json.dump([{'rec':r,'phase':ph,'count':n,'start':a,'end':z,'rows':sorted(keys)} for r,ph,n,a,z,keys in runinfo],open('/tmp/command-lattices-'+label.lower()+'.json','w'),ensure_ascii=False)
