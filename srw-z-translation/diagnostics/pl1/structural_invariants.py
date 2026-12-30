import json,sys,struct,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/tools');sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools')
import apply_pl_translation as apt,banlz
links=json.load(open('/tmp/structural-links.json'));items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()))
stats=collections.Counter();tails=collections.Counter();ops=collections.Counter();ctx=collections.Counter();var=collections.Counter();bad=[]
for key,ls in links.items():
 rec,off=map(int,key.split(':'));b=bytes(items[rec][1])
 for p,op,context,variant,sid in ls:
  w=struct.unpack_from('<8I',b,p);stats['links']+=1;ops[op]+=1;ctx[context]+=1;var[variant]+=1;tails[tuple(w[5:])]+=1
  if any(w[5:]):bad.append((rec,off,p,w))
print('links',stats['links'],'opcodes',ops.most_common(40));print('contexts',ctx.most_common(30));print('variants',var.most_common(40));print('tails',tails.most_common(20));print('nonzero tails',len(bad));print('samples',bad[:10])
