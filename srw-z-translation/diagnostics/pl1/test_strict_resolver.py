import sys,json,collections,re
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools')
import pl1_resolver as pr

def norm(s):
 s=pr._base_name(s or '')
 return re.sub(r'[・\s\u3000]','',s)
def compatible(table,identity):
 forms={norm(identity['owner']),norm(identity.get('alias') or '')}
 forms.discard('')
 for k in ('given','surname','alias'):
  value=table.get(k) or ''
  if not value or value in pr.PLACEHOLDERS:continue
  nv=norm(value)
  if not nv:continue
  if not any(nv in f or f in nv for f in forms):return False
 return True

def strict_match(self,identity,table,visible):
 variants=self._table_variants(table)
 if not variants:
  return visible not in pr.DYNAMIC_SPEAKERS and visible not in pr.UNKNOWN_SPEAKERS and bool(visible)
 return compatible(table,identity)
pr.SpeakerResolver._table_matches=strict_match
stage=pr.StageRows(Path('google_drive/stage.bin'),with_links=True)
raw=json.load(open('/tmp/command-stream-links-v5.json'))
for key,ls in raw.items():
 rec,off=map(int,key.split(':'));stage._links.setdefault(rec,{})[off]=[(x[0],x[4]) for x in ls]
resolver=pr.SpeakerResolver.from_paths(Path('google_drive/compdata.bn'),Path('google_drive/MtVZknPt.bin'),Path('srw-z-translation/translations/pl1/PL/widoki/00_postacie.md'),stage)
bound,problems=pr.resolve_reading_entries(Path('srw-z-translation/translations/pl1/PL'),stage,resolver)
stats=collections.Counter(x['resolution']['status'] for x in bound);reasons=collections.Counter(x['resolution'].get('reason') for x in bound if x['resolution']['status']=='unresolved')
print('bound',len(bound),'problems',len(problems),'stats',stats,'reasons',reasons)
for sp in ['デュランダル','ディアナ','キエル','メディック','ミハエル','マルチナ','マルチーノ','マリア','サラ','レイ','？？？','$n']:
 c=collections.Counter(x['resolution']['status']+':'+x['resolution'].get('reason','') for x in bound if x['resolution'].get('visible')==sp)
 print(sp,c)
for x in bound:
 r=x['resolution']
 if r['status']=='unresolved' and r.get('table_ids') and any(i in {185,285,287,300,441,527} for i in r['table_ids']):
  print('CONFLICT',x['file'],x['scene'],x['entry']['element'],r.get('visible'),r.get('reason'),r.get('table_ids'))
