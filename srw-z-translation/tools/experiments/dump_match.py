"""Positive control: match hashes from the PCSX2 dump (inputs/dump/lista_dump.txt) against the ISO textures."""
import sys, collections, xxhash
sys.path.insert(0, '/home/user/mtgcrawler/srw-z-translation/local/work')
import full_match as fm
names = [l.strip().lstrip('\ufeff') for l in open('/home/user/mtgcrawler/srw-z-translation/local/inputs/dump/lista_dump.txt', encoding='utf-8-sig') if l.strip()]
fm.TEX0 = {}
fm.CLUT = collections.defaultdict(list)
for n in names:
    p = n[:-4].split('-')
    fm.TEX0.setdefault(int(p[0], 16), []).append(n)
    if len(p) >= 3 and len(p[1]) == 16:
        fm.CLUT[int(p[1], 16)].append(n)
print('dump TEX0 hashes', len(fm.TEX0), 'CLUT hashes', len(fm.CLUT))
stats = {'errors': collections.Counter(), 'pics': collections.Counter(), 'tested': 0, 'clut_tested': 0, 'recs': {}}; hits = []
for arc, sz in [('tbg.bin', 'tbgsize.bin'), ('trb.bin', 'trbsize.bin'), ('tci.bin', 'tcisize.bin'), ('tici.bin', 'ticisize.bin')]:
    try:
        fm.run(arc, sz, stats, hits)
    except Exception as e:
        print('ERR', arc, e)
print('stats', {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in stats.items()})
print('HITS', len(hits))
for h in hits[:30]: print(h)
