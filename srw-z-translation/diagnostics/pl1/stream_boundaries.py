import sys,struct,collections
from pathlib import Path
sys.path.insert(0,'srw-z-translation/vendor/retro-trans/tools');import banlz
items=list(banlz.decompress_all(Path('google_drive/stage.bin').read_bytes()))
starts={1:0xa90,2:0xf20,3:0x750,4:0x14a0,13:0xc00,185:0x1080}
allowed={1,0x4b,0x16,0x7e}
for rec,start in starts.items():
 b=bytes(items[rec][1]);print('\nREC',rec,'start',hex(start),'len',hex(len(b)))
 counts=collections.Counter();last=None
 for k in range((len(b)-start)//32):
  p=start+32*k;op=struct.unpack_from('<I',b,p)[0];counts[op]+=1
  if op not in allowed:
   print('first other at k',k,'p',hex(p),'op',hex(op),'words',[hex(x) for x in struct.unpack_from('<8I',b,p)])
   for q in range(max(start,p-96),min(len(b),p+160),32):print(' ',hex(q),hex(struct.unpack_from('<I',b,q)[0]))
   break
  last=(k,p,op)
 else:print('no other through end')
 print('counts before other',[(hex(x),n) for x,n in counts.most_common()],'last',last)
