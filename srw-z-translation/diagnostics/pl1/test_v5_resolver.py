import sys,json,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools')
import pl1_resolver as pr
stage=pr.StageRows(Path('google_drive/stage.bin'),with_links=True)
raw=json.load(open('/tmp/command-stream-links-v5.json'))
for key,ls in raw.items():
 rec,off=map(int,key.split(':'));stage._links.setdefault(rec,{})[off]=[(x[0],x[4]) for x in ls]
resolver=pr.SpeakerResolver.from_paths(Path('google_drive/compdata.bn'),Path('google_drive/MtVZknPt.bin'),Path('srw-z-translation/translations/pl1/PL/widoki/00_postacie.md'),stage)
bound,problems=pr.resolve_reading_entries(Path('srw-z-translation/translations/pl1/PL'),stage,resolver)
stats=collections.Counter(x['resolution']['status'] for x in bound);reasons=collections.Counter(x['resolution'].get('reason') for x in bound if x['resolution']['status']=='unresolved')
print('bound',len(bound),'problems',len(problems),'stats',stats,'reasons',reasons)
for x in bound:
 r=x['resolution']
 if r['status']!='resolved':print(x['file'],x['scene'],x['entry']['element'],x['row']['rec'],hex(x['row']['off']),repr(r.get('visible')),r['status'],r.get('reason'),r.get('table_ids'))
print('selected')
for sp in ['デュランダル','ディアナ','キエル','メディック','ミハエル','マルチナ','マルチーノ','マリア','サラ','レイ','？？？','$n']:
 c=collections.Counter(x['resolution']['status']+':'+x['resolution'].get('reason','') for x in bound if x['resolution'].get('visible')==sp)
 print(sp,c)
