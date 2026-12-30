# Execute setup from the two diagnostic scripts without their reports.
import sys,json,collections,re
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');import pl1_resolver as pr

def norm(s):return re.sub(r'[・\s\u3000]','',pr._base_name(s or ''))
def comp(t,identity):
 forms={norm(identity['owner']),norm(identity.get('alias') or '')};forms.discard('')
 for k in ('given','surname','alias'):
  v=t.get(k) or ''
  if not v or v in pr.PLACEHOLDERS:continue
  nv=norm(v)
  if nv and not any(nv in f or f in nv for f in forms):return False
 return True
def strict(self,identity,table,visible):
 if not self._table_variants(table):return visible not in pr.DYNAMIC_SPEAKERS and visible not in pr.UNKNOWN_SPEAKERS and bool(visible)
 return comp(table,identity)
stage=pr.StageRows(Path('google_drive/stage.bin'),with_links=True)
for key,ls in json.load(open('/tmp/command-stream-links-v5.json')).items():
 rec,off=map(int,key.split(':'));stage._links.setdefault(rec,{})[off]=[(x[0],x[4]) for x in ls]
paths=(Path('google_drive/compdata.bn'),Path('google_drive/MtVZknPt.bin'),Path('srw-z-translation/translations/pl1/PL/widoki/00_postacie.md'))
old=pr.SpeakerResolver.from_paths(*paths,stage);bound,_=pr.resolve_reading_entries(Path('srw-z-translation/translations/pl1/PL'),stage,old)
oldres={(x['file'],x['scene'],x['entry']['element']):x['resolution'] for x in bound}
pr.SpeakerResolver._table_matches=strict
new=pr.SpeakerResolver.from_paths(*paths,stage);bound2,_=pr.resolve_reading_entries(Path('srw-z-translation/translations/pl1/PL'),stage,new)
changes=[]
for x in bound2:
 key=(x['file'],x['scene'],x['entry']['element']);a=oldres[key];b=x['resolution']
 if (a['status'],a.get('display'),a.get('reason')) != (b['status'],b.get('display'),b.get('reason')):
  changes.append((key,a,b,x['row']))
print('changes',len(changes));print('by old/new',collections.Counter((a['status'],a.get('reason'),b['status'],b.get('reason')) for _,a,b,_ in changes));print('by ids',collections.Counter(tuple(sorted(set(a.get('table_ids',[])+b.get('table_ids',[])))) for _,a,b,_ in changes))
for key,a,b,r in changes:
 if set(a.get('table_ids',[])+b.get('table_ids',[])) != {185,285,287,300,441}:print(key,'old',a['status'],a.get('display'),a.get('reason'),a.get('table_ids'),'new',b['status'],b.get('display'),b.get('reason'),b.get('table_ids'),'visible',b.get('visible'))
