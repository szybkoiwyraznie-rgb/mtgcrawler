import sys,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools')
from pl1_resolver import load_speaker_table,load_characters,_variants,_base_name,PLACEHOLDERS
T=load_speaker_table(Path('google_drive/compdata.bn'));C=load_characters(Path('google_drive/MtVZknPt.bin'))
def compatible(t,c):
 identity=_variants(c['owner'])|_variants(c['alias'])
 bad={}
 for k in ('given','surname','alias'):
  v=t[k]
  if not v or v in PLACEHOLDERS:continue
  if not (_variants(v)&identity):bad[k]=v
 return bad
stats=collections.Counter();groups=collections.defaultdict(list)
for i,t in T.items():
 ci=t['char_index']
 if ci>=len(C):stats['no_char']+=1;continue
 c=C[ci];bad=compatible(t,c)
 if bad:
  stats['bad']+=1;groups[(i,t['given'],t['surname'],t['alias'],c['owner'],c['alias'],tuple(bad.items()))].append(i)
 else:stats['ok']+=1
print('stats',stats,'groups',len(groups))
for k,v in sorted(groups.items(),key=lambda kv:kv[0][0]):print(k)
