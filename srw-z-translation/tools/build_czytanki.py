#!/usr/bin/env python3
"""Generator Czytanek SRW Z: skład i układ jak w Czytankach SRW OE i SRW Y.

    python tools/build_czytanki.py                    # -> build/czytanki/srwz_czytanki_PL_v1.0.zip
    python tools/build_czytanki.py --out FOLDER --version 1.1

Sześć plików, układ jak w OE/Y plus osobne teksty systemowe:
  README.md                        zakres, zasady odczytu, spis misji
  srwz_scenariusz_PL.md            scenariusz fabularny (bez wstawek technicznych)
  srwz_system_i_samouczki.md       teksty systemowe, zapowiedzi i samouczki
  srwz_mech_catalog_PL.md          katalog maszyn: parametry, ruch, uzbrojenie
  srwz_pilot_catalog_PL.md         katalog postaci: parametry, umiejętności, Duchy
  srwz_mission_deployments.md      pod każdą misją: grupy, karty maszyn i pilotów, hasła, serie

ISO nie jest potrzebne: teksty są w najnowszym ``translations/plN``, a liczby w
``data/czytanki-dane.json`` (odczyt: ``czytanki_dane.py --iso``). Czego dane nie
mówią, tego w kartach nie ma; braki przekładu są oznaczone, nie zgadywane.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from srwz_build import measure                                       # noqa: E402
from srwz_views import Views, newest, norm, parse                             # noqa: E402

BASE = HERE.parent
TEXTS = newest(BASE / 'translations')
JP = re.compile(r'[぀-ヿ一-鿿]')
# W grze tytuły mieszczą się w wąskim polu, w Czytance mogą być pełne.
TITLES = {'Wędr. mechanik': 'Wędrowny mechanik', 'Odbić Inst. Fotonowy': 'Odbić Instytut Fotonowy',
          'Tańcz. zmora': 'Tańcząca zmora'}
SERIES = ('マジンガーＺ', 'グレートマジンガー', 'ＵＦＯロボ グレンダイザー', 'ゲッターロボＧ', '宇宙戦士バルディオス',
          '宇宙大帝ゴッドシグマ', '無敵超人ザンボット３', '無敵鋼人ダイターン３', '超時空世紀オーガス', '戦闘メカ ザブングル',
          '機動戦士Ｚガンダム', '機動戦士ガンダム 逆襲のシャア', '∀ガンダム', '機動新世紀ガンダムＸ',
          '機動戦士ガンダムＳＥＥＤ ＤＥＳＴＩＮＹ', 'ＯＶＥＲＭＡＮキングゲイナー', 'ＴＨＥビッグオー', '超重神グラヴィオン',
          '超重神グラヴィオンツヴァイ', '創聖のアクエリオン', '交響詩篇エウレカセブン', 'バンプレストオリジナル')
SIZE = {1: 'S', 2: 'M', 3: 'L', 4: '2L', 5: '3L'}
RANK = 'SABCD'
MOVE = ((1, 'powietrze'), (2, 'ląd'), (4, 'woda'))
NEED = {1: 'Newtype', 2: 'Newtype (X)', 3: 'Technika refu', 4: 'Oversense'}      # umiejętność wymagana przez broń
TOKENS = {'$c': '[nazwa oddziału]', '$n': '{bohater}', '$f': '{bohater}', '$F': '{bohater}', '$l': '{bohater}'}


def table(head, align, rows, wrap_last=0):
    """Tabela Markdown o równych kolumnach; długa ostatnia kolumna łamie się na kolejne wiersze."""
    body = []
    for r in rows:
        r = [str(x) for x in r]
        parts = []
        if wrap_last and len(r[-1]) > wrap_last:
            cur = ''
            for w in r[-1].split():
                if cur and len(cur) + 1 + len(w) > wrap_last:
                    parts.append(cur)
                    cur = w
                else:
                    cur = f'{cur} {w}'.strip()
            parts.append(cur)
        body.append(r[:-1] + [parts[0]] if parts else r)
        body += [[''] * (len(r) - 1) + [p] for p in parts[1:]]
    body = [[x.replace('|', '\\|') for x in r] for r in body]
    w = [max(3, *(len(r[i]) for r in [head] + body)) for i in range(len(head))]
    cell = lambda r: '| ' + ' | '.join(x.rjust(n) if a == '>' else x.ljust(n) for x, n, a in zip(r, w, align)) + ' |'
    rule = '| ' + ' | '.join('-' * (n - 1) + ':' if a == '>' else '-' * n for n, a in zip(w, align)) + ' |'
    return '\n'.join([cell(head), rule] + [cell(r) for r in body])


def ranks(r):
    return ' · '.join(f'{n} {RANK[v]}' for n, v in zip(('Powietrze', 'Ląd', 'Woda', 'Kosmos'), r) if v < 5)


def prose(texts):
    return [' '.join(p.split()) + '\n' for t in texts for p in re.split(r'\n\s*\n', t) if p.strip()]


# Kolor znacznika strony sprawdzony w grze; 1-3 sterują się same (faza wroga).
SIDES = ((1, 'Jednostki gracza'), (4, 'Sojusznicy sterowani przez grę'), (8, 'Strona trzecia (żółty znacznik)'),
         (12, 'Strona czwarta (zielony znacznik)'), (16, 'Wrogowie'))


class Book:
    def __init__(self, version):
        self.version = version
        self.v = Views(TEXTS / 'widoki')
        self.d = json.loads((BASE / 'data/czytanki-dane.json').read_text(encoding='utf-8'))
        self.bios = self.v.bios()
        self.series = [self.v.find(s.replace(' ', '　')) or self.v.find(s) for s in SERIES[:-1]] + ['Original']
        self.gaps = defaultdict(set)
        enc = self.d['encyklopedia']
        self.people = {norm(p.get('CHFN', '')): p for p in enc['postacie']}
        self.scenes = self._scenes()

    # ------------------------------------------------------------ słownik
    def tr(self, jp, what):
        if not JP.search(jp):
            return jp
        pl = self.v.find(jp)
        if not pl:
            self.gaps[what].add(jp)
        return pl or jp

    def person(self, jp, full=''):
        names = self.v.names.get(norm(jp), {})
        if names:
            return names.get(norm(full)) or next(iter(names.values()))
        return self.v.short.get(norm(jp)) or self.tr(jp, 'postacie')

    def origin(self, e):
        jp = (e or {}).get('PRDC')
        return 'brak wpisu w słowniku postaci' if not jp else 'Original' if 'オリジナル' in jp else self.v.find(jp) or jp

    def bio(self, entry):
        """Najdłuższy opis z encyklopedii gry, który ma polski tekst (gra trzyma krótszy i dłuższy)."""
        texts = sorted((t for t in ((entry or {}).get('DSCR'), (entry or {}).get('DSC2')) if t), key=len, reverse=True)
        pls = [self.bios.get(norm(t)) for t in texts]
        if texts and not pls[0]:
            self.gaps['dłuższe opisy encyklopedii' if any(pls) else 'opisy encyklopedii'].add(
                entry.get('CHFN') or entry.get('RBTN') or entry.get('WORD') or '?')
        return next((' '.join(p.split()) for p in pls if p), None)

    def size(self, entry):
        """Wzrost, masa i pilot z encyklopedii maszyn."""
        out = [f'**{name}:** {measure(entry[tag])}' for name, tag in (('Wysokość', 'HEIT'), ('Masa', 'WEIT')) if (entry or {}).get(tag)]
        if (entry or {}).get('PLTN'):
            jp = entry['PLTN']
            pl = next(iter(self.v.names.get(norm(jp), {}).values()), None) or self.v.find(jp)
            out += [f'**Pilot w encyklopedii:** {pl}'] if pl else []
        return ' · '.join(out)

    # ------------------------------------------------------------- sceny
    def _scenes(self):
        plan = json.loads((TEXTS / 'patch-plan.json').read_text(encoding='utf-8'))
        info, rows = {s['scene']: s for s in plan['scenes']}, defaultdict(dict)
        for r in plan['rows']:
            rows[r['scene']][r['element']] = r
        out = []
        for f in sorted((TEXTS / 'sceny').glob('*.md')):
            text = f.read_text(encoding='utf-8')
            heads = list(re.finditer(r'^## Scena (\d+)/\d+ — (\S+)\n(?:- odcinek: .*\n)?- trasa: (.*)\n(?:- odcinek gry: (.*)\n)?', text, re.M))
            parsed = parse(f)
            starts = [m.start() for m in heads] + [len(text)]
            at = 0
            for k, m in enumerate(heads):
                n = int(m[1])
                own = [int(x) for x in re.findall(r'^(\d+)\. \[', text[starts[k]:starts[k + 1]], re.M)]
                chunk, at = parsed[at:at + len(own)], at + len(own)
                if [e['n'] for e in chunk] != own:
                    raise SystemExit(f'{f.name} scena {n}: numery kwestii nie zgadzają się z plikiem')
                ep = re.match(r'(\d+) „(.*?)["”]', m[4] or '')
                title = ep and (self.v.find(ep[2]) or self.v.find('　' + ep[2]))
                s = info[n]
                out.append(dict(n=n, rec=s['record'], file=m[2], route=m[3], ep=ep and int(ep[1]),
                                title=TITLES.get(title, title), jp=ep and ep[2],
                                items=[{**e, 'pl': e['pl'] or rows[n].get(e['n'], {}).get('pl', '')} for e in chunk],
                                off={i: r['off'] for i, r in rows[n].items()},
                                full=s['empty'] == 0, filled=s['entries'] - s['empty'], all=s['entries']))
        for s in out:                                 # stg_003a, stg_003b: części jednego odcinka
            m = re.match(r'stg_\d+([a-c])\.bin', s['file'])
            s['part'] = f', część {"abc".index(m[1]) + 1}' if m else ''
        return out

    def extra(self, s):
        """Teksty systemowe i samouczki idą do osobnego pliku, nie do scenariusza."""
        return s['n'] == 1 or 'samouczek' in s['route']

    def hero(self, s):
        """W Czytance $n/$F to Setsuko tylko w jej prologu; wszędzie indziej Rand."""
        return 'Setsuko' if 'Setsuko' in s['route'] and 'prolog' in s['route'] else 'Rand'

    def heading(self, s):
        if s['ep'] is None:
            return 'Teksty systemowe i zapowiedzi' if s['n'] == 1 else 'Samouczek' if 'samouczek' in s['route'] else s['route']
        if 'samouczek' in s['route']:
            return f"Samouczek: {s['title']}"
        r = s['route']
        who = ('Setsuko, ' if 'Setsuko' in r else 'Rand, ' if 'Rand' in r else 'Pacyfik, ' if r == 'Pacyfik' else
               'Gallia, ' if r == 'Gallia' else 'ścieżka A, ' if r.startswith('ścieżka A') else
               'ścieżka B, ' if r.startswith('ścieżka B') else 'ZEUTH, ' if r.startswith('ZEUTH') else 'ZAFT, ' if r.startswith('ZAFT') else '')
        if 'wybór' in r or 'rozgałęzienia' in r:
            return f"Rozgałęzienie po odcinku {s['ep']} — {s['title']}"
        return f"{who}odcinek {s['ep']}{s['part']} — {s['title']}"

    def say(self, text, s=None):
        for a, b in TOKENS.items():
            text = text.replace(a, b)
        if s:
            text = text.replace('{bohater}', self.hero(s))
        return re.sub(r'《(.*?)》', r'*\1*', re.sub(r'<-?\d+>', '', text)).replace('\n', ' ').strip()

    def line(self, s, e, data, quote=False):
        """Jedna kwestia: `**Imię:** tekst` albo cytat warunkowy."""
        off = s['off'].get(e['n'])
        who = e['meta'].get('mówi', '').strip()
        full = data['mowcy'].get(str(off), '')
        name = '???' if who == '？？？' else TOKENS.get(who) or (self.person(who, full) if who else '')
        if name == '{bohater}':
            name = self.hero(s)
        if JP.search(name):                     # w polu mówcy bywa warunek zdarzenia, nie imię
            name = ''
        if not e['pl']:
            text = f'**{name}:** *(brak przekładu)*'
            return text if not quote else '> ' + text, False
        pl = self.say(e['pl'], s)
        opts = re.findall(r'「([^」]*)」', pl)
        if len(opts) > 1:
            rows = [f'**{name or "Wybór"}:**'] + [f'- {o}' for o in opts]
            if quote:
                rows = ['> ' + r for r in rows]
            return '\n'.join(rows), True
        if e['label'] == 'Narracja' or e['jp'].startswith('（'):
            pl = pl.strip('（）')
            text = f'**{name}:** *({pl.replace("*", "")})*' if name else pl
        else:
            text = f'**{name}:** {pl}' if name else pl
        return ('> ' + text if quote else text), True

    def place(self, cap):
        return (self.v.find(cap) or cap).strip('–～- ')

    def scene_body(self, s):
        """Kwestie w kolejności gry, nie w kolejności napisów w rekordzie.

        W STAGE.BIN dymki mapy (typ 1) stoją przed przerywnikami (typ 0/2). Który
        przerywnik gra *przed* bitwą, mówi strumień poleceń nakładki (0x594f98):
        typ 17 przed pierwszym typem 5. To ``otwarcie`` z czytanki-dane (ELF 0x140ef0,
        JT 0x434140; Rand odc. 1: bazar id 1, potem Geraba na mapie, potem id 2).
        Podpisy ～…～ zostają na swoich offsetach, więc kolejny etap przerywnika
        (aukcja Garroda) ma własny nagłówek. Wstęp mapy to grupy spoza
        ``warunkowe`` (pierwszy start_event nakładki); ``zakonczenie`` to op 15
        po ost. komendzie ≥5000 w skrypcie z op 31 (zwycięstwo). Stoi po
        warunkowych, jeszcze na mapie, pod ``#### Zakończenie mapy``. Zejście
        (przerywnik 17 po typie 5): własny ～…～ albo ``### Koniec mapy taktycznej``.
        """
        data = self.d['sceny'][str(s['rec'])]
        mowa, cond = data.get('mowa', {}), set(data.get('warunkowe', []))
        first_type1 = min((g for t, g in mowa.values() if t == 1), default=None)
        cond.discard(first_type1)
        missing = count = 0
        out, near = [], []
        map_on = seen_cond = dumped = post_on = ended = False
        pending, end_lines = defaultdict(list), defaultdict(list)
        caps = list(data['podpisy'])
        open_list = list(data.get('otwarcie', []))
        opening = set(open_list)
        end_list = list(data.get('zakonczenie', []))
        ending = set(end_list)

        def tg(e):
            off = s['off'].get(e['n'])
            if off is None:
                return None, None, None
            t, g = mowa.get(str(off), [None, None])
            return off, t, g

        def flush():
            if near:
                out.append('\n'.join(near) + '\n')
                near.clear()

        def take(e, quote=False):
            nonlocal missing, count
            text, ok = self.line(s, e, data, quote=quote)
            missing += not ok
            count += ok
            return text

        def dump_cond():
            nonlocal dumped
            if dumped or not pending:
                return
            flush()
            out.append('#### Dialogi warunkowe\n')
            for g in sorted(pending):
                out.append('\n'.join(pending[g]) + '\n')
            dumped = True

        def dump_ending():
            nonlocal ended
            dump_cond()
            if ended:
                return
            ended = True
            blocks = ['\n'.join(end_lines[g]) + '\n' for g in end_list if end_lines.get(g)]
            if not blocks:
                return
            flush()
            out.append('#### Zakończenie mapy\n')
            out.extend(blocks)

        def emit(e, *, map_ok=True):
            nonlocal map_on, seen_cond, post_on
            off, typ, g = tg(e)
            skip = typ == 0 and '「' not in e['jp'] and '（' not in e['jp']
            is_cond = typ == 1 and g in cond
            will_post = map_on and typ in (0, 2) and g not in opening and not post_on
            cap_here = False
            while caps and off is not None and caps[0][0] <= off:
                if will_post:
                    dump_ending()
                elif map_on:
                    dump_cond()
                flush()
                out.append(f"### {self.place(caps.pop(0)[1])}\n")
                cap_here = True
            if is_cond:
                seen_cond = True
                return
            if typ == 1 and g in ending:
                return
            if map_ok and typ == 1 and not map_on:
                flush()
                out.append('### Mapa taktyczna\n')
                map_on = True
            if seen_cond:
                dump_cond()
            if will_post:
                post_on = True
                dump_ending()
                if not cap_here:
                    flush()
                    out.append('### Koniec mapy taktycznej\n')
            if skip:
                count += bool(e['pl'])
                missing += not e['pl']
                return
            near.append(take(e))

        for e in s['items']:
            off, typ, g = tg(e)
            skip = typ == 0 and '「' not in e['jp'] and '（' not in e['jp']
            if not skip and typ == 1 and g in cond:
                pending[g].append(take(e))
            elif not skip and typ == 1 and g in ending:
                end_lines[g].append(take(e))

        for g in open_list:
            for e in s['items']:
                if tg(e)[2] == g:
                    emit(e, map_ok=False)
            flush()
        for e in s['items']:
            if tg(e)[2] in opening:
                continue
            emit(e)
        dump_ending()
        flush()
        while caps:
            out.append(f"### {self.place(caps.pop(0)[1])}\n")
        return out, count, missing

    def scenario(self):
        story_scenes = [s for s in self.scenes if s['full'] and not self.extra(s)]
        out = [f'# Super Robot Wars Z — scenariusz do czytania ({TEXTS.name.upper()})\n',
               f'*{len(story_scenes)} scen · Czytanki v{self.version}*\n',
               'Scenariusz fabularny w jednym pliku. Teksty systemowe i samouczki są w `srwz_system_i_samouczki.md`, '
               'zestawienie jednostek w `srwz_mission_deployments.md`. '
               'Narracje otwierające gry stoją przed pierwszym odcinkiem każdej trasy.\n',
               '**Uwaga dla czytelnika:** kolejność jest jak w grze, nie jak napisy w rekordzie sceny. '
               'Przerywnik przed bitwą (w Rand odc. 1: bazar) stoi przed *Mapą taktyczną*, bo tak każe '
               'strumień poleceń nakładki, nie kolejność bloków w pliku. '
               'Kolejny etap przerywnika — zmiana miejsca — ma własny nagłówek. '
               'Po wstępie bitwy idą dialogi warunkowe (dołączenie, starcie, zestrzelenie; bez kolejności wewnątrz '
               'sekcji — gra nie podaje wyzwalacza), potem stałe zakończenie mapy (`#### Zakończenie mapy`), potem zejście '
               '(`### Koniec mapy taktycznej`, chyba że przerywnik ma własny podpis miejsca). '
               'W prologu Setsuko imię bohatera to Setsuko; we wszystkich pozostałych misjach — Rand. '
               '`[nazwa oddziału]` to nazwa, którą gracz nadał oddziałowi.\n', '---\n']
        story = defaultdict(list)
        for e in self.v.of('00_narracje_prologu.md'):
            m = re.search(r'\(vpro (\d+)\)', e['meta'].get('źródło', ''))
            story[int(m[1])].append(e['pl'])
        count = missing = 0
        for s in self.scenes:
            if not s['full'] or self.extra(s):
                continue
            out.append(f"# {self.heading(s)}\n")
            for k in PROLOGUE.get(s['file'], ()):
                out += ['## Narracja otwierająca\n'] + prose(story.pop(k))
            body, n, m = self.scene_body(s)
            out += body
            count, missing = count + n, missing + m
            out.append('---\n')
        out += ['# Pozostałe narracje\n', 'Teksty przerywników między odcinkami, w kolejności danych gry. '
                'Dane nie mówią, po którym odcinku gra je pokazuje, więc stoją tu osobno.\n']
        for k in sorted(story):
            out += [f'## Narracja {k}\n'] + prose(story[k])
        out.append('---\n')
        rest = [s for s in self.scenes if not s['full'] and not self.extra(s)]
        if rest:
            out += ['# Czego jeszcze nie ma w scenariuszu\n',
                    'Te sceny nie mają kompletnego przekładu, więc nie wchodzą do tego wydania.\n',
                    '\n'.join(f"- {self.heading(s)}: {s['filled']} z {s['all']} kwestii" for s in rest) + '\n',
                    *([f'Gra zawiera też {204 - len(self.scenes)} dalszych scen, których tłumacz jeszcze nie oddał.\n'] if len(self.scenes) < 204 else [])]
        self.stat = dict(sceny=len(story_scenes), kwestie=count, braki=missing)
        return '\n'.join(out)

    def extras(self):
        """Teksty systemowe, zapowiedzi i samouczki — poza scenariuszem fabularnym."""
        rows = [s for s in self.scenes if s['full'] and self.extra(s)]
        out = [f'# Super Robot Wars Z — teksty systemowe i samouczki ({TEXTS.name.upper()})\n',
               f'*{len(rows)} scen · Czytanki v{self.version}*\n',
               'Menu, zapowiedzi i samouczki gry. Nie są częścią scenariusza fabularnego.\n', '---\n']
        n = m = 0
        for s in rows:
            out.append(f"# {self.heading(s)}\n")
            body, a, b = self.scene_body(s)
            out += body
            n, m = n + a, m + b
            out.append('---\n')
        self.stat['system'] = n
        self.stat['braki'] += m
        self.stat['kwestie'] += n
        return '\n'.join(out)

    # ------------------------------------------------------------- karty
    def weapons(self, guns):
        rows = []
        for slot, name, shoot, power, lo, hi, hit, crit, ammo, en, will, terrain, kind, flags, area, need, level in guns:
            tags = [t for b, t in ((2, 'ALL'), (4, 'TRI'), (8, 'PLA'), (16, 'łączona')) if kind & b and kind < 32]
            tags += ['MAP'] * area + ['P'] * (flags & 1) + ['wiązka'] * (flags >> 1)
            text = ('Strzał' if shoot else 'Wręcz') + (f' · **{", ".join(tags)}**' if tags else '') + f' · krytyk {crit:+d}'
            if max(terrain) < 5:
                text += ' · ' + ' '.join(a + RANK[v] for a, v in zip(('P:', 'L:', 'W:', 'K:'), terrain))
            rows.append([slot, self.tr(name, 'bronie'), power, f'{lo}–{hi}' if lo != hi else lo, hit, en, ammo, will, f'{NEED[need]} L{level}' if need else '—', text])
        return table(['Miejsce', 'Nazwa', 'Moc bazowa', 'Zasięg', 'Trafienie', 'EN', 'Amunicja', 'Morale', 'Warunek', 'Zdolności'],
                     '><><>>>><<', rows)

    def abilities(self, z):
        t, rows = self.d['zdolnosci'], []
        rows += [t['cechy'][str(k)] for k in z['cechy']]
        rows += [t['unik'][str(z['unik'])]] if str(z['unik']) in t['unik'] else []
        rows += [t[kind][str(z[kind])] for kind in ('overskill', 'bariera', 'pancerz') if z[kind]]
        rows += [t['sprzet'][str(k)] for k in z['sprzet']]
        return [[self.tr(n, 'zdolności'), ' '.join(self.tr(d, 'opisy zdolności').split())] for n, d in rows]

    def mech_card(self, m, level='##', bio=True):
        entry = self.d['encyklopedia']['maszyny'][m['wpis']] if m['wpis'] < len(self.d['encyklopedia']['maszyny']) else None
        out = [f"{level} {self.tr(m['nazwa'], 'maszyny')}\n"]
        if m['seria'] < len(self.series):
            out.append(f"**Seria:** {self.series[m['seria']]}\n")
        text = bio and entry and self.bio(entry)
        if text:
            out += ['**Encyklopedia:**\n', text + '\n']
        facts = bio and self.size(entry)
        if facts:
            out.append(facts + '\n')
        out.append(table(['Parametr', 'Wartość bazowa'], '<>', [
            ('HP', m['hp']), ('EN', m['en']), ('Pancerz', m['pancerz']), ('Mobilność', m['zwrotnosc']),
            ('Celność', m['celownik'])]) + '\n')
        move = ', '.join(n for b, n in MOVE if m['typ'] & b) or 'brak danych'
        out.append(f"**Ruch:** {m['ruch']} ({move}) · **Rozmiar:** {SIZE.get(m['rozmiar'], '?')} · **Sloty części:** {m['czesci']}\n")
        out.append(f"**Teren:** {ranks(m['rangi'])}\n")
        own = self.abilities(m['zdolnosci'])
        if own:
            out += [f'{level}# Macierzyste zdolności maszyny\n', table(['Zdolność', 'Opis'], '<<', own, 90) + '\n']
        if m['bron']:
            out += [f'{level}# Uzbrojenie i wymienione działania\n', self.weapons(m['bron']) + '\n']
        return '\n'.join(out)

    def pilot_name(self, p):
        e = self.d['encyklopedia']['postacie']
        full = e[p['wpis']].get('CHFN', '') if p['wpis'] < len(e) else ''
        alias = self.person(p['alias'], full) if p['alias'] else ''
        whole = next(iter(self.v.names.get(norm(full), {}).values()), None) if full else None
        generic = whole and alias and not any(w in whole for w in alias.split())
        return (alias if generic or not whole else whole), full

    def pilot_card(self, p, level='##', bio=True):
        name, full = self.pilot_name(p)
        out = [f'{level} {name}\n']
        if p['seria'] < len(self.series):
            out.append(f"**Seria:** {self.series[p['seria']]}\n")
        text = bio and full and self.bio(self.people.get(norm(full)))
        if text:
            out += ['**Encyklopedia:**\n', text + '\n']
        out.append(table(['Parametr', 'Wartość bazowa'], '<>', list(zip(
            ('Walka wręcz', 'Strzelectwo', 'Obrona', 'Technika', 'Unik', 'Celność'), p['staty'])) + [('SP', p['sp'])]) + '\n')
        out.append(f"**Teren:** {ranks(p['rangi'])}\n")
        if p['umiejetnosci']:
            rows = []
            for k, (n, lv) in enumerate(p['umiejetnosci']):
                jp, desc = self.d['umiejetnosci'][n] if n < len(self.d['umiejetnosci']) else ('?', '')
                now = sum(x <= 1 for x in lv)
                title = self.tr(jp, 'umiejętności') + (f' L{now}' if len(lv) > 1 and now else '')
                rows.append([k + 1, title, ', '.join(map(str, sorted(set(lv)))) or '—', ' '.join(self.tr(desc, 'opisy umiejętności').split())])
            out += ['**Umiejętności pilota:**\n', table(['Slot', 'Umiejętność', 'Poz. nauki', 'Opis'], '><><', rows, 70) + '\n']
        if p['duchy']:
            rows = []
            for k, (n, lv, cost) in enumerate(p['duchy']):
                jp, desc = self.d['duchy'][n] if n < len(self.d['duchy']) else ('?', '')
                rows.append([k + 1, self.tr(jp, 'Duchy'), lv, cost, ' '.join(self.tr(desc, 'opisy Duchów').split())])
            out += ['**Komendy Ducha:**\n', table(['Slot', 'Duch', 'Poz. nauki', 'Koszt SP', 'Efekt bazowy'], '><>><', rows, 74) + '\n']
        return '\n'.join(out)

    def best(self, rows, key, weight):
        """Jedna karta na nazwę: rekord z największą ilością danych, przy remisie pierwszy."""
        out = {}
        for r in rows:
            k = key(r)
            if k and (k not in out or weight(r) > weight(out[k])):
                out[k] = r
        return out

    def real_mechs(self):
        ok = [m for m in self.d['mechy'] if m['nazwa'] and m['hp'] and 'ダミー' not in m['nazwa'] and '予備' not in m['nazwa']]
        return self.best(ok, lambda m: (m['seria'], self.tr(m['nazwa'], 'maszyny')), lambda m: (len(m['bron']), sum(map(bool, m['zdolnosci'].values())), m['hp'] > 1))

    def real_pilots(self):
        ok = [p for p in self.d['piloci'] if p['alias'] and '予備' not in p['alias'] and 'ダミー' not in p['alias'] and any(p['staty'])]
        got = self.best(ok, lambda p: (p['seria'], self.pilot_name(p)[0]), lambda p: (len(p['duchy']), len(p['umiejetnosci'])))
        words = {(s, w) for s, n in got if ' ' in n for w in n.split()}
        return {k: p for k, p in got.items() if k not in words}      # „Rand” przy karcie „Rand Travis” to ta sama postać

    def catalog(self, title, intro, cards, render):
        out = [f'# {title}\n', f'*{len(cards)} kart · Czytanki v{self.version}*\n', '## Jak czytać ten katalog\n', intro + '\n']
        last = None
        for (series, name), r in sorted(cards.items(), key=lambda x: x[0][0]):
            if series != last:
                last = series
                out += ['---\n', f"# {self.series[series] if series < len(self.series) else 'Seria nieznana'}\n"]
            else:
                out.append('---\n')
            out.append(render(r))
        return '\n'.join(out)

    def mech_catalog(self):
        return self.catalog('Super Robot Wars Z — katalog maszyn', '\n'.join((
            '- Nazwy, serie i opisy pochodzą z polskiego przekładu gry; kolejność jest kolejnością serii i rekordów w grze.',
            '- Parametry są bazowe, bez ulepszeń, poziomu pilota i terenu. Przy powtórzonej nazwie pokazano jeden rekord, ten z największą ilością danych; wersja wroga może mieć inne HP.',
            '- Rangi terenu: S najlepsza, potem A, B, C, D.',
            '- Uzbrojenie: `Trafienie` i `krytyk` to premie broni, `Morale` to wymagany próg. ALL, TRI i PLA to rodzaje ataku klucza; ALL trafia cały klucz, TRI wymaga szyku Tri, PLA to atak do wspólnego ostrzału. MAP to broń obszarowa, P działa także po ruchu, `wiązka` to atak wiązkowy.',
            '- Listy broni są przypisane do maszyn tak, jak robi to gra (tablica uzbrojenia w jej danych). Obejmują też bronie odblokowywane później.',
            '- `Warunek` to umiejętność pilota i jej poziom, bez których broni nie da się użyć.',
            '- `Sloty części` to liczba części, które można założyć. Zdolności podano tak, jak pokazuje je ekran maszyny; Overskill każdej maszyny działa inaczej.')),
            self.real_mechs(), self.mech_card)

    def pilot_catalog(self):
        return self.catalog('Super Robot Wars Z — katalog postaci', '\n'.join((
            '- Parametry są bazowe, przed wzrostem z poziomem i szkoleniem za PP.',
            '- `Poz. nauki` przy umiejętności to kolejne poziomy pilota, na których rośnie jej poziom; liczba po nazwie (L1, L2…) to poziom posiadany od początku.',
            '- Przy powtórzonym imieniu pokazano jeden rekord, ten z największą ilością danych.',
            '- Postacie bez opisu nie mają wpisu w encyklopedii gry albo ich opis nie jest jeszcze przetłumaczony.')),
            self.real_pilots(), self.pilot_card)

    # -------------------------------------------------------- rozstawienia
    def deployments(self):
        words = [(w.get('WORD', ''), w) for w in self.d['encyklopedia']['hasla'] if len(w.get('WORD', '')) > 1]
        out = ['# Predefiniowane rozmieszczenia w misjach: mechy i jednostki bojowe\n',
               f'Zestawienie misji zwrotki {TEXTS.name.upper()}, na wzór czytanki SRW OE i SRW Y: listy jednostek oraz profile maszyn i postaci pod każdą misją.\n',
               '## Zakres i zasady odczytu\n', '\n'.join((
                   '- **Źródło:** tablice jednostek, kluczy i wejść zapisane w rekordzie sceny, czytane tak jak robi to gra.',
                   '- **Strony:** podział na sojuszników, wrogów i stronę trzecią pochodzi z danych klucza. To strona w chwili wejścia; wydarzenie w misji może ją później zmienić.',
                   '- **Jednostki gracza:** stały skład i posiłki, które kod sceny sam wpisuje (wywołanie 0x1b02a0).',
                   '- **Wejścia:** numer oznacza osobne wystawienie jednostek (początek misji albo wydarzenie) w kolejności danych. Warunków i tury wejścia nie odczytano.',
                   '- **Trudność:** gra wybiera wariant wejścia według liczby punktów SR. Gdy skład zależy od poziomu, liczba kluczy stoi osobno dla EASY, NORMAL i HARD.',
                   '- **Parametry:** są bazowe. Przy powtórzonej nazwie w misji pokazano jeden rekord, ten z największą ilością danych.',
                   '- **Encyklopedia:** opis stoi przy pierwszym wystąpieniu w dokumencie, a przy następnych jest pomijany. Gdy gra ma krótszą i dłuższą wersję opisu, podajemy dłuższą.',
                   '- **Hasła:** pod misją stoją hasła słownika gry, których japoński tytuł występuje w jej dialogach.',
                   '- **Braki:** gdy rekord nie ma danych, sekcja się nie pojawia.')) + '\n',
               '## Katalog misji\n']
        shown, stats = set(), [0, 0]
        for s in self.scenes:
            if not s['full'] or s['n'] == 1:
                continue
            data = self.d['sceny'][str(s['rec'])]
            out.append(f"### {self.heading(s)}\n")
            n_keys = sum(len(w) for w in data['fale'])
            n_units = sum(len(q['jednostki']) for w in data['fale'] for q in w)
            n_player = sum(len(b) for b in data.get('gracz') or ())
            if n_units or n_player:
                bits = []
                if n_player:
                    bits.append(f'stały skład gracza ({n_player})')
                if n_units:
                    bits.append(f'{n_keys} kluczy ({n_units} jednostek) po stronie przeciwnika i gości')
                out.append('W rekordzie sceny: ' + ' oraz '.join(bits) + '.\n')
            sides, mechs, pilots, series = defaultdict(Counter), {}, {}, set()
            tier = {}                                   # fala -> (numer zestawu, poziom trudności)
            for k, trio in enumerate(data['trudnosc']):
                for name, w in zip(('HARD', 'NORMAL', 'EASY'), trio):
                    tier.setdefault(w, (k, []))[1].append(name)
            order, seen = {}, {}
            for w in range(len(data['fale'])):          # trzy warianty jednej fali to jedno wejście
                key = ('t', tier[w][0]) if w in tier else ('f', w)
                order[w] = seen.setdefault(key, len(seen) + 1)
            entries = defaultdict(lambda: defaultdict(Counter))
            for w, wave in enumerate(data['fale']):
                for q in wave:
                    crew = Counter()
                    for m, p, lv, _, _ in q['jednostki']:
                        mech, pilot = self.d['mechy'][m], self.d['piloci'][p]
                        if not mech['nazwa'] or '透明' in mech['nazwa'] or 'ダミー' in mech['nazwa']:
                            continue
                        crew[self.tr(mech['nazwa'], 'maszyny'), self.pilot_name(pilot)[0], lv] += 1
                        mechs.setdefault((mech['seria'], self.tr(mech['nazwa'], 'maszyny')), []).append(mech)
                        pilots.setdefault((pilot['seria'], self.pilot_name(pilot)[0]), []).append(pilot)
                        series |= {mech['seria'], pilot['seria']}
                    if not crew:
                        continue
                    text = '; '.join(f'**{m}**{f" ×{n}" if n > 1 else ""} — pilot główny: {p}, LV {lv}' for (m, p, lv), n in crew.items())
                    label = q['nazwa'] and (self.v.find(q['nazwa']) or self.person(q['nazwa']))
                    side = next(t for top, t in SIDES if q['strona'] < top)
                    for level in tier[w][1] if w in tier else ['']:
                        entries[side][order[w], text + (f' — grupa: {label}' if label else '')][level] += 1
            for bi, batch in enumerate(data.get('gracz') or (), 1):
                for row in batch:
                    m, p, lv, crew = row[0], row[1], row[2], row[3] if len(row) > 3 else []
                    if not (0 <= m < len(self.d['mechy']) and 0 <= p < len(self.d['piloci'])):
                        continue
                    mech, pilot = self.d['mechy'][m], self.d['piloci'][p]
                    if not mech['nazwa'] or '透明' in mech['nazwa'] or 'ダミー' in mech['nazwa']:
                        continue
                    mn, pn = self.tr(mech['nazwa'], 'maszyny'), self.pilot_name(pilot)[0]
                    mechs.setdefault((mech['seria'], mn), []).append(mech)
                    pilots.setdefault((pilot['seria'], pn), []).append(pilot)
                    series |= {mech['seria'], pilot['seria']}
                    extra = []
                    for sp in crew:
                        if not 0 <= sp < len(self.d['piloci']):
                            continue
                        sub = self.d['piloci'][sp]
                        sn = self.pilot_name(sub)[0]
                        extra.append(sn)
                        pilots.setdefault((sub['seria'], sn), []).append(sub)
                        series.add(sub['seria'])
                    text = f'**{mn}** — pilot główny: {pn}' + (f', LV {lv}' if lv else '')
                    if extra:
                        text += ' — załoga: ' + ', '.join(extra)
                    entries['Jednostki gracza'][bi, text][''] += 1
            for _, side in SIDES:
                if side not in entries:
                    continue
                out.append(f'**{side}:**\n')
                lines = []
                for (w, text), levels in entries[side].items():
                    n = set(levels.values())
                    if '' in levels or (len(levels) == 3 and len(n) == 1):
                        count = f' — kluczy: {n.pop()}' if max(n) > 1 else ''
                    else:
                        count = ' — kluczy: ' + ', '.join(f'{t} {levels[t]}' for t in ('EASY', 'NORMAL', 'HARD') if t in levels)
                    lines.append((w, f'  - {text} — wejście {w}{count}'))
                    stats[1] += max(levels.values()) * text.count('**') // 2
                out.append('\n'.join(t for _, t in sorted(lines, key=lambda x: x[0])) + '\n')
            if entries:
                stats[0] += 1
            else:
                out.append('Rekord sceny nie zawiera tabeli jednostek.\n')
            out.append('---\n')
            if mechs:
                out.append('#### Domyślne mechy i jednostki w misji\n')
                for key, rows in sorted(mechs.items(), key=lambda x: x[0][1].lower()):
                    m = max(rows, key=lambda m: (len(m['bron']), sum(map(bool, m['zdolnosci'].values()))))
                    out += [self.mech_card(m, bio=('m', key) not in shown), '---\n']
                    shown.add(('m', key))
                out.append('#### Domyślni piloci w misji\n')
                for key, rows in sorted(pilots.items(), key=lambda x: x[0][1].lower()):
                    p = max(rows, key=lambda p: (len(p['duchy']), len(p['umiejetnosci'])))
                    out += [self.pilot_card(p, bio=('p', key) not in shown), '---\n']
                    shown.add(('p', key))
            text, talk = '', {}
            for e in s['items']:
                text += norm(e['jp'])
                who = e['meta'].get('mówi', '').strip()
                if who and who not in ('？？？',) and not who.startswith('$'):
                    full = data['mowcy'].get(str(s['off'].get(e['n'])), '')
                    name = self.person(who, full)
                    if JP.search(name):          # warunek zdarzenia w polu mówcy, nie imię
                        continue
                    talk.setdefault(name, (who, full))
            have = {n for _, n in pilots}
            only = {n: x for n, x in talk.items() if not any(n == h or n in h.split() for h in have)}
            if only:
                out.append('#### Postacie występujące tylko w dialogach\n')
                for n in sorted(only, key=str.lower):
                    who, full = only[n]
                    owners = list(self.v.names.get(norm(who), {}))
                    e = self.people.get(norm(full)) or (self.people.get(owners[0]) if len(owners) == 1 else None)
                    out.append(f"#### {next(iter(self.v.names.get(norm(e['CHFN']), {}).values()), n) if e else n}\n")
                    out.append(f"**Seria:** {self.origin(e)}\n")
                    key = ('d', norm(e['CHFN'])) if e else None
                    if e and key not in shown and self.bio(e):
                        out += ['**Encyklopedia:**\n', self.bio(e) + '\n']
                        shown.add(key)
                    out.append('---\n')
            hits = [(self.tr(t, 'hasła'), w) for t, w in words if norm(t) in text]
            if hits:
                out.append('#### Hasła encyklopedii w dialogach tej misji\n')
                for t, w in hits:
                    b = self.bio(w) if ('h', t) not in shown else 'Opis przy wcześniejszej misji.'
                    shown.add(('h', t))
                    out += [f'**{t}**\n', (b or 'Opis bez przekładu.') + '\n']
                out.append('---\n')
            named = sorted(self.series[k] for k in series if k < len(self.series))
            if named:
                out += ['#### Serie reprezentowane w tej misji\n', '\n'.join(f'- {n}' for n in named) + '\n', '---\n']
        self.stat['misje z tabelą'], self.stat['jednostki'] = stats
        return '\n'.join(out)

    def readme(self, nm, np):
        done, rest = [s for s in self.scenes if s['full'] and not self.extra(s)], [s for s in self.scenes if not s['full']]
        gaps = ', '.join(f'{k}: {len(v)}' for k, v in sorted(self.gaps.items()))
        return '\n'.join((
            f'# Czytanki SRW Z — zwrotka {TEXTS.name.upper()}, wydanie v{self.version}\n',
            f"Skład i układ są takie jak w Czytankach SRW OE i SRW Y. Wydanie obejmuje {self.stat['sceny']} scen fabularnych z kompletnym przekładem ({self.stat['kwestie']} kwestii).\n",
            '- [srwz_scenariusz_PL.md](srwz_scenariusz_PL.md) — scenariusz fabularny',
            '- [srwz_system_i_samouczki.md](srwz_system_i_samouczki.md) — teksty systemowe, zapowiedzi i samouczki',
            f'- [srwz_mech_catalog_PL.md](srwz_mech_catalog_PL.md) — katalog maszyn ({nm})',
            f'- [srwz_pilot_catalog_PL.md](srwz_pilot_catalog_PL.md) — katalog postaci ({np})',
            f"- [srwz_mission_deployments.md](srwz_mission_deployments.md) — zestawienie jednostek i profili pod misjami ({self.stat['jednostki']} wpisów jednostek)\n",
            'Liczby pochodzą z danych gry i są bazowe. Warunków i tur wejścia posiłków nie odczytano, więc dokumenty ich nie podają.\n',
            f'Brakujący polski tekst zostaje po japońsku. Liczba takich nazw i opisów: {gaps or "brak"}.\n',
            '## Spis\n', '\n'.join('- ' + self.heading(s) for s in done) + '\n',
            *(['## Poza wydaniem (przekład niekompletny)\n', '\n'.join(f"- {self.heading(s)}: {s['filled']} z {s['all']} kwestii" for s in rest) + '\n'] if rest else [])))


# Narracje 1 i 2 otwierają trasy (sprawdzone w grze). Miejsca pozostałych dane nie podają.
PROLOGUE = {'stg_001.bin': (1,), 'stg_010.bin': (2,)}


def build(version):
    b = Book(version)
    files = {'srwz_scenariusz_PL.md': b.scenario(), 'srwz_system_i_samouczki.md': b.extras(),
             'srwz_mech_catalog_PL.md': b.mech_catalog(),
             'srwz_pilot_catalog_PL.md': b.pilot_catalog(), 'srwz_mission_deployments.md': b.deployments()}
    files['README.md'] = b.readme(len(b.real_mechs()), len(b.real_pilots()))
    # litery i cyfry pełnej szerokości mają sens tylko w grze
    half = {**{c: c - 0xFEE0 for c in range(0xFF01, 0xFF5F)}, 0x3000: ' '}
    return b, {k: files[k].translate(half) for k in sorted(files)}


def main():
    from srwz_build import VERSION
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=BASE / 'build/czytanki', type=Path)
    ap.add_argument('--version', default=VERSION)
    ap.add_argument('--folder', type=Path, help='zapisz też luźne pliki do nowego folderu')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    dst = a.out / f'srwz_czytanki_PL_v{a.version}.zip'
    if dst.exists():
        raise SystemExit(f'{dst} już istnieje; podaj nowy numer wersji (--version).')
    b, files = build(a.version)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n, t in files.items():
            info = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, t.encode())
    if a.folder:
        a.folder.mkdir(parents=True)
        for n, t in files.items():
            (a.folder / n).write_text(t, encoding='utf-8')
    print(b.stat, {k: len(v) for k, v in b.gaps.items()})
    for n, t in files.items():
        print(f'  {n}: {len(t.encode())} B')
    print(f'{dst}\n{dst.stat().st_size} B, SHA-256 {hashlib.sha256(dst.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
