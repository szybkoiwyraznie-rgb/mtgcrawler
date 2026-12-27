import re, collections, json
LIST = '/home/user/mtgcrawler/srw-z-translation/local/inputs/keys/lista.txt'
OUT = '/home/user/mtgcrawler/srw-z-translation/local/work/keys.json'
PSM = {0: 'PSMCT32', 1: 'PSMCT24', 2: 'PSMCT16', 10: 'PSMCT16S', 19: 'PSMT8', 20: 'PSMT4', 27: 'PSMT8H', 36: 'PSMT4HL', 44: 'PSMT4HH'}
pat = re.compile(r'^([0-9a-f]{1,16})-([0-9a-f]{1,16})-([0-9a-f]{8})\.png$')
rows, bad = [], []
for raw in open(LIST, encoding='utf-8-sig').read().splitlines():
    s = raw.strip()
    if not s:
        continue
    m = pat.match(s)
    if not m:
        bad.append(s)
        continue
    tex0, clut, bits = int(m.group(1), 16), int(m.group(2), 16), int(m.group(3), 16)
    psm = bits & 63
    tw = (bits >> 6) & 15
    th = (bits >> 10) & 15
    rows.append(dict(name=s, tex0=f'{tex0:016x}', clut=f'{clut:016x}', bits=f'{bits:08x}',
                     psm=psm, psm_name=PSM.get(psm, str(psm)), w=1 << tw, h=1 << th))
print('names', len(rows), 'unparsed', len(bad), bad[:5])
print('by format', collections.Counter(r['psm_name'] for r in rows).most_common())
print('by size', collections.Counter((r['w'], r['h']) for r in rows).most_common(12))
print('unique tex0', len({r['tex0'] for r in rows}), 'unique clut', len({r['clut'] for r in rows}))
for t in ('fe99b6ef2b13d416', '1ac866a6f07aa832'):
    print('check', t, t in {r['tex0'] for r in rows})
json.dump(rows, open(OUT, 'w'), indent=0)
print('saved', OUT)
