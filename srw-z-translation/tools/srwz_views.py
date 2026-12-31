#!/usr/bin/env python3
"""Polskie teksty z plików tłumacza (``widoki/*.md``) jako jeden słownik.

Gra trzyma te same napisy w kilku miejscach naraz (program, COMPDATA, sceny,
encyklopedia), więc każda powierzchnia patcha sama szuka swoich japońskich
napisów w słowniku, zamiast dostawać z góry ustaloną listę plików.
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

WS = re.compile(r'[\s\u3000]+')
HEAD = re.compile(r'^(\d+)\. \[(.+?)\](?:[ \t]+(.*))?$')
META = re.compile(r'^(limit|tokeny|EN|blok|bloki|seria|postać|właściciel|mechy|część|umiejętność|'
                  r'źródło|nazwa spirita|spirit|termin|mówi|kontekst|broń|robot)\s*:\s*(.*)$')


def norm(text: str) -> str:
    return WS.sub('', text)


def brackets(jp: str, pl: str) -> str:
    """Tłumacz pisze bez nawiasów dymka; dokładamy te, które ma oryginał."""
    for a, b in ('「」', '（）', '『』'):
        if jp.lstrip().startswith(a):
            pl = pl.strip()
            half = {'（': '(', '）': ')'}
            pl = pl if pl.startswith((a, half.get(a, a))) else a + pl
            if jp.rstrip().endswith(b) and not pl.endswith((b, half.get(b, b))):
                pl += b
    return pl


def parse(path: Path) -> list[dict]:
    out, cur, field = [], None, None
    for line in path.read_text(encoding='utf-8').splitlines():
        m = HEAD.match(line)
        if m:
            cur = {'n': int(m[1]), 'label': m[2], 'file': path.name, 'jp': [], 'pl': [], 'meta': {}}
            out.append(cur)
            field = None
            continue
        if cur is None:
            continue
        t = line.strip()
        m = META.match(t)
        if t.startswith('JP:') or t.startswith('PL:'):
            field = t[:2].lower()
            cur[field].append(t[3:].strip())
        elif m or t.startswith('(powtórzenie') or t.startswith('(element zbędny'):
            field = None
            if m:
                cur['meta'][m[1]] = m[2]
        elif field and line.startswith('   '):
            cur[field].append(t)
        else:
            field = None
    for e in out:
        e['jp'], e['pl'] = '\n'.join(e['jp']).strip(), '\n'.join(e['pl']).strip().replace('{ }', ' ')
    return out


def newest(root) -> Path:
    """Najnowszy folder tłumaczenia (translations/plN) z planem dialogów i widokami."""
    found = [(int(p.name[2:]), p) for p in Path(root).glob('pl*')
             if p.name[2:].isdigit() and (p / 'patch-plan.json').exists() and (p / 'widoki').is_dir()]
    if not found:
        raise SystemExit(f'Brak tłumaczenia w {root}')
    return max(found)[1]


class Views:
    #: pierwszeństwo, gdy ten sam japoński napis ma w plikach różne tłumaczenia
    ORDER = ('03_roboty.md', '06_spirity.md', '04_bronie.md', '05_umiejetnosci.md', '07_przedmioty.md',
             '08_interfejs.md', '09_encyklopedia.md', '10_synopsy.md', '11_nazwy_map.md', '00_postacie.md', '12_uzupelnienia.md', '14_brakujace.md')

    def __init__(self, folder):
        self.folder = Path(folder)
        self.entries = {p.name: parse(p) for p in sorted(self.folder.glob('*.md'))}
        if not self.entries:
            raise SystemExit(f'Brak plików z tłumaczeniem w {folder}')
        self.words, self.exact, self.conflicts = {}, {}, []
        self.signs = {}                       # pojedyncze znaki; tylko w programie, bo gdzie indziej to przypadkowe dane
        self.terrain = {}                     # nazwy pól mapy; „海” na mapie to Morze, a w statystykach skrót
        self.short = {}                       # krótsze wersje tam, gdzie gra kopiuje napis do ciasnego bufora
        for f in self.ORDER:
            for e in self.entries.get(f, ()):
                if e['label'] == 'Skrót':
                    self.short[norm(e['jp'])] = e['pl']
                elif e['label'] == 'Teren':
                    self.terrain[e['jp']] = e['pl']
                elif e['label'] == 'Znak':
                    self.signs[e['jp']] = e['pl']
                else:
                    self._add(e)
        self.quotes = {}                      # (blok lub None, JP) -> PL
        for e in self.entries.get('02_cytaty_bitewne.md', ()):
            if e['jp'] and e['pl']:
                blocks = re.findall(r'\d+', e['meta'].get('blok') or e['meta'].get('bloki') or '')
                for b in [int(x) for x in blocks] + [None]:
                    self.quotes.setdefault((b, norm(e['jp'])), e)
        for e in self.entries.get('13_okrzyki_bitewne.md', []) + [
                e for e in self.entries.get('14_brakujace.md', ()) if e['label'] == 'Kwestia bitewna']:
            if e['jp'] and e['pl']:
                self.quotes.setdefault((None, norm(e['jp'])), e)
        self.names = self._names()

    def _add(self, e):
        if not (e['jp'] and e['pl']):
            return
        self.exact.setdefault(e['jp'], e)     # 空陸海宇 i 空　陸　海　宇 to dwa różne napisy
        k = norm(e['jp'])
        old = self.words.setdefault(k, e)
        if old['pl'] != e['pl']:
            self.conflicts.append((old, e))

    def _names(self):
        """Nazwy z dymków: pełne nazwy i aliasy; alias wspólny dla kilku osób zależy od właściciela."""
        out = defaultdict(dict)
        for e in self.entries.get('00_postacie.md', ()):
            if e['pl']:
                out[norm(e['jp'])][norm(e['meta'].get('postać', e['jp']))] = e['pl']
        return out

    def get(self, jp: str):
        e = self.exact.get(jp) or self.words.get(norm(jp))
        return e['pl'] if e else self.quote(jp)

    def quote(self, jp: str, block=None):
        e = self.quotes.get((block, norm(jp))) or self.quotes.get((None, norm(jp)))
        return brackets(jp, e['pl']) if e else None

    def of(self, file: str, label: str | None = None):
        return [e for e in self.entries.get(file, ()) if e['pl'] and (label is None or e['label'] == label)]

    def bios(self) -> dict[str, str]:
        """Opisy encyklopedii (krótsze i dłuższe wersje): tekst japoński -> polski."""
        rows = self.of('01_biosy.md') + self.of('09_encyklopedia.md', 'Definicja')
        rows += self.of('14_brakujace.md', 'Biogram') + self.of('14_brakujace.md', 'Hasło') + self.of('14_brakujace.md', 'Pozostałe')
        out = {}
        for e in rows:
            out.setdefault(norm(e['jp']), e['pl'])
        return out

    def lines(self, jp: str):
        """Napis wielowierszowy złożony z kilku osobno tłumaczonych fragmentów."""
        rows, out, i, hit = jp.split('\n'), [], 0, False
        while i < len(rows):
            for j in range(len(rows), i, -1):
                pl = self.get('\n'.join(rows[i:j]))
                if pl and norm(''.join(rows[i:j])):
                    out.append(pl)
                    i, hit = j, True
                    break
            else:
                if re.search(r'[぀-ヿ一-鿿]', rows[i]):
                    return None
                out.append(rows[i])
                i += 1
        return '\n'.join(out) if hit else None

    def find(self, jp: str):
        return self.get(jp) or (self.lines(jp) if '\n' in jp else None)
