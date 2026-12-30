import sys
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools')
from pl1_resolver import load_speaker_table,load_characters,NameDictionary,_owner_forms,_variants
T=load_speaker_table(Path('google_drive/compdata.bn'));C=load_characters(Path('google_drive/MtVZknPt.bin'));D=NameDictionary(Path('srw-z-translation/translations/pl1/PL/widoki/00_postacie.md'))
ids=[107,185,285,287,300,304,441,527,627,628,629,630,631,632,633,634,635,0,405,733,702,703,713]
for i in ids:
 t=T[i];ci=t['char_index'];c=C[ci] if ci<len(C) else None
 print('\nID',i,'TABLE',t)
 print(' ZKN',None if c is None else {k:c[k] for k in ['index','owner','alias','series']})
 if c:
  print(' ZKN fields',c['fields'])
  for owner in sorted({c['owner'],c['alias']}):
   if owner:print('  dict full',owner,D.full.get(owner))
  for alias in sorted({c['owner'],c['alias'],t['given'],t['surname'],t['alias']}):
   if alias:
    for owner in sorted({c['owner'],t['given'],t['surname'],t['alias']}):
     if D.aliases.get((alias,owner)):print('  dict alias',alias,owner,D.aliases[(alias,owner)])
