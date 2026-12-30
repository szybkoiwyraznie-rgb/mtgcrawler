import sys,collections,json,time
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import pl1_resolver as pr
root=Path('.');t=time.time();stage=pr.StageRows(root/'google_drive/stage.bin',with_links=True);print('stage',len(stage.rows),'time',time.time()-t)
resolver=pr.SpeakerResolver.from_paths(root/'google_drive/compdata.bn',root/'google_drive/MtVZknPt.bin',root/'srw-z-translation/translations/pl1/PL/widoki/00_postacie.md',stage);print('resolver time',time.time()-t)
bound,problems=pr.resolve_reading_entries(root/'srw-z-translation/translations/pl1/PL',stage,resolver);print('bound',len(bound),'problems',len(problems),'time',time.time()-t)
stats=collections.Counter();reasons=collections.Counter();speakers=collections.defaultdict(collections.Counter);examples=collections.defaultdict(list)
for x in bound:
 r=x['resolution'];stats[r['status']]+=1
 if r['status']!='resolved':
  reasons[r['reason']]+=1;speakers[x['entry'].get('speaker') or ''][r['reason']]+=1
  if len(examples[r['reason']])<8:examples[r['reason']].append((x['file'],x['scene'],x['entry']['element'],x['row']['rec'],x['row']['off'],r['visible'],r['table_ids']))
 else:
  speakers[x['entry'].get('speaker') or '']['resolved']+=1
print('stats',stats);print('reasons',reasons)
for k,v in examples.items():print('\n',k,v)
print('\nselected speaker statuses')
for sp in ['サラ','レイ','？？？','$n','デュランダル','ディアナ','キエル','マリア','ブレーカー','頭翅','音翅','クワトロ、またはカミーユを撃墜する。']:
 print(sp,dict(speakers[sp]))
 for x in bound:
  if (x['entry'].get('speaker') or '')==sp:
   r=x['resolution'];print(' example',x['file'],x['scene'],x['entry']['element'],x['row']['rec'],x['row']['off'],r['status'],r.get('display'),r.get('reason'),r.get('table_ids'),r.get('identity'));break
Path('/tmp/pl1-resolution.json').write_text(json.dumps([{'file':x['file'],'scene':x['scene'],'element':x['entry']['element'],'rec':x['row']['rec'],'off':x['row']['off'],'resolution':x['resolution']} for x in bound],ensure_ascii=False,indent=2),encoding='utf-8')
