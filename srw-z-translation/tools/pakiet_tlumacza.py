#!/usr/bin/env python3
"""Pełna paczka dla tłumacza z tym, co już jest po polsku (układ jak w pakiecie v25).

    python tools/pakiet_tlumacza.py --iso "SRWZ.iso"      # -> build/plik_dla_tlumacza_v26.zip

Podstawą są pliki z ``build/plik_dla_tlumacza`` (cały japoński tekst) i najnowsze tłumaczenie
``translations/plN``. Wynik ma ten sam układ: README.md, sceny.zip, widoki.zip.

  1. Sceny i widoki, które tłumacz już oddał, idą z obecnym polskim tekstem i poprawkami.
  2. Sceny bez zwrotki idą z pustym ``PL:``.
  3. ``14_brakujace.md``: napisy, których nie było w żadnym pliku. Lista powstaje z próbnej budowy
     patchera na oryginalnym ISO, więc nowy brak trafia tu sam. Plik zapisujemy też w translations/plN.

Bez ``--iso`` lista braków zostaje taka, jaka jest w repozytorium.
"""
from __future__ import annotations

import argparse
import io
import re
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import srwz_build                                                     # noqa: E402
from srwz_views import newest, norm, parse                            # noqa: E402

BASE = HERE.parent
OLD = BASE / 'build/plik_dla_tlumacza'
NAME = '14_brakujace.md'
TEXT = re.compile(r'[\s\u3000-\u30ff\u4e00-\u9fff\uff01-\uff5e…―～‐∀∞ν×Ⅱ♪\x20-\x7e]+')
KANJI, KANA = re.compile('[一-鿿]'), re.compile('[ぁ-ヿ]')
ASCII = {c: None for c in range(0x21, 0x7F)}
SKIP = {'黒ベタ', '「無音（本番では表示しません）……………」'}          # znaczniki techniczne, gra ich nie pokazuje
HEAD = """# Brakujące napisy — SRW Z

Teksty, których nie było w plikach 00-13 ani w scenach: rzadkie kwestie bitewne, dłuższe wersje biogramów, streszczenia odcinków, hasła, cele misji, podpisy miejsc i napisy bazaru. Zasady są te same co w pozostałych plikach: polski wpisujesz po `PL:`, w jednej linii, bez nawiasów `「」`. `[Kwestia bitewna]`: do 3 linii po 42 znaki, linię dzielisz znakiem `\\n`. `[Biogram]`, `[Streszczenie odcinka]`: akapity łamie narzędzie. `[Podpis miejsca]`: bez znaków `～`, narzędzie dopisze myślniki. `[Aktor]`: nazwisko alfabetem łacińskim. Linia `blok:` to numer bloku w srvc.bin; ten sam blok to ten sam mówca.
"""


def real(text: str) -> bool:
    """Odsiewa bajty programu, które tylko wyglądają na japońskie znaki."""
    t = norm(text)
    if t in map(norm, SKIP) or not TEXT.fullmatch(text) or len(t) < 2 or len(t) < 6 and t.translate(ASCII) != t:
        return False
    return len(t) > 2 and bool(KANA.search(t)) or bool(re.fullmatch('[一-鿿々]{2,}', t))


def label(text: str) -> str:
    t = text.strip('\u3000 \n')
    if t.startswith('～') and t.endswith('～') and '\n' not in t:
        return 'Podpis miejsca'
    if len(t) > 150:
        return 'Streszczenie odcinka' if text.endswith('\n') else 'Hasło'
    if re.search('撃墜|ターン|全滅|到達|クリア|勝利条件', t):
        return 'Cel misji'
    return 'Pozostałe'


def missing(rep: dict, known: set[str], quotes: set[str]) -> list[dict]:
    out, seen = [], set()

    def add(kind, jp, known=known, **meta):
        jp = '\n'.join(r.strip('\u3000 ') for r in jp.replace('\\n', '\n').split('\n')).strip()
        if norm(jp) not in known | seen:
            seen.add(norm(jp))
            out.append(dict(label=kind, jp=jp, meta=meta))

    for t in rep.get('sceny_bez_przekladu', {}):
        body = t.partition('\n')[2]
        if real(t) and not {norm(body), norm(body).strip('「」（）'), norm(t).strip('「」（）')} & known:
            add(label(t), t)
    for kind, key in (('Oddział', 'oddzialy_bez_przekladu'), ('Wiersz streszczenia', 'streszczenia_bez_przekladu')):
        for t in rep.get(key, {}):
            if real(t):
                add(kind, t)
    for t in rep.get('encyklopedia_bez_przekladu', {}):
        tag, _, jp = t.partition(': ')
        add({'DSCR': 'Biogram', 'DSC2': 'Biogram', 'ACTR': 'Aktor'}.get(tag, 'Nazwa'), jp)
    for t in rep.get('cytaty_bez_przekladu', {}):
        if t not in SKIP:
            b = rep['cytaty_bloki'][t]
            add('Kwestia bitewna', t, quotes, **{'blok' if len(b) == 1 else 'bloki': ', '.join(map(str, sorted(b)))})
    order = ['Cel misji', 'Podpis miejsca', 'Oddział', 'Pozostałe', 'Streszczenie odcinka', 'Wiersz streszczenia', 'Hasło', 'Nazwa',
             'Aktor', 'Biogram', 'Kwestia bitewna']
    return sorted(out, key=lambda e: (order.index(e['label']), int(re.findall(r'\d+', e['meta'].get('blok', '9999'))[0])))


def render(entries: list[dict]) -> str:
    limit = {'Kwestia bitewna': 'do 3 linii po 42 znaki', 'Cel misji': 'do 48 znaków w linii', 'Oddział': 'do 22 znaków',
             'Podpis miejsca': 'do 40 znaków', 'Wiersz streszczenia': 'do 48 znaków', 'Aktor': 'do 24 znaków'}
    out = [HEAD]
    for n, e in enumerate(entries, 1):
        out.append(f"{n}. [{e['label']}]")
        out += [f'   {k}: {v}' for k, v in e['meta'].items() if k in ('blok', 'bloki')]
        out.append(f"   limit: {limit.get(e['label']) or 'do ' + str(2 * len(e['jp'])) + ' znaków'}")
        out.append('   JP: ' + e['jp'].replace('\n', '\n   '))
        out.append('   PL: ' + e.get('pl', '').replace('\n', '\n   ') if e.get('pl') else '   PL:')
        out.append('')
    return '\n'.join(out)


def pack(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', help='oryginalne ISO (tylko do odczytu); odświeża listę braków')
    ap.add_argument('--version', type=int, default=26)
    ap.add_argument('--out', type=Path, default=BASE / 'build')
    a = ap.parse_args()
    dst = a.out / f'plik_dla_tlumacza_v{a.version}.zip'
    if dst.exists():
        raise SystemExit(f'{dst} już istnieje; podaj nowy numer (--version).')
    texts = newest(BASE / 'translations')
    scenes, views = ({n: z.read(n) for n in z.namelist()} for z in (zipfile.ZipFile(OLD / 'sceny.zip'), zipfile.ZipFile(OLD / 'widoki.zip')))
    whole = {**scenes}
    scenes.update({p.name: p.read_bytes() for p in (texts / 'sceny').glob('*.md')})
    views.update({p.name: p.read_bytes() for p in (texts / 'widoki').glob('*.md')})
    if a.iso:
        with tempfile.TemporaryDirectory() as t:
            known, quotes = set(), set()
            for name, data in {**whole, **views}.items():
                f = Path(t) / name
                f.write_bytes(data)
                for e in parse(f) if name != NAME else ():
                    known |= {norm(e['jp']), norm(e['jp']).strip('「」（）')}
                    if name.startswith(('02_', '13_')):
                        quotes.add(norm(e['jp']))
            rep, _ = srwz_build.build(a.iso, texts / 'patch-plan.json', texts / 'widoki', None, Path(t) / 'rep.json', lambda *_: None)
        done = parse(texts / 'widoki' / NAME) if (texts / 'widoki' / NAME).exists() else []
        done = [e for e in done if e['pl']]
        entries = done + missing(rep, known | {norm(e['jp']) for e in done}, quotes | {norm(e['jp']) for e in done})
        views[NAME] = render(entries).encode()
        (texts / 'widoki' / NAME).write_bytes(views[NAME])
    count = {'sceny': [0, 0], 'widoki': [0, 0]}
    for kind, files in (('sceny', scenes), ('widoki', views)):
        for name, data in files.items():
            for m in re.finditer(r'^   PL:(.*)$', data.decode('utf-8'), re.M):
                count[kind][0] += 1
                count[kind][1] += not m[1].strip()
    readme = (BASE / 'docs/PAKIET_README.md').read_text(encoding='utf-8')
    for k, v in (('WERSJA', a.version), ('ZWROTKA', texts.name.upper()), ('SCENY', count['sceny'][0]), ('SCENY_PUSTE', count['sceny'][1]),
                 ('WIDOKI', count['widoki'][0]), ('WIDOKI_PUSTE', count['widoki'][1]), ('PLIKI', len(views))):
        readme = readme.replace('{' + k + '}', str(v))
    a.out.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(pack({'README.md': readme.encode(), 'sceny.zip': pack(scenes), 'widoki.zip': pack(views)}))
    print(f'{dst}: {dst.stat().st_size} B; pól PL i pustych: {count}')


if __name__ == '__main__':
    main()
