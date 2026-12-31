#!/usr/bin/env python3
"""Wczytanie zwrotki od tłumacza: nowy folder translations/plN, z którego powstają patcher i Czytanki.

    python tools/importuj_zwrotke.py --zwrotka Z_PL3.zip --iso "SRWZ.iso"

  1. Bierze pliki .md ze zwrotki (ZIP, także z sceny.zip i widoki.zip w środku, albo folder).
  2. Element po elemencie łączy je z obecnym tłumaczeniem: wypełnione ``PL:`` ze zwrotki wygrywa, puste bierze
     tekst obecny. Zwrotka może więc być częściowa i może powstać na starszej wersji paczki.
  3. Nakłada ``translations/poprawki.json``: gdy zwrotka ma dokładnie dawny tekst, zostaje nasza poprawka.
  4. Wiąże dialogi z miejscami w grze (patch-plan.json) i zapisuje raport.

Niczego nie nadpisuje: wynik trafia do folderu z kolejnym numerem. Zmieniony tekst ``JP:`` albo numeracja przerywa import.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor/retro-trans/tools')]

import build_pl1_plan                                                 # noqa: E402
import srwz_disc as disc                                              # noqa: E402
from srwz_views import newest, norm                                  # noqa: E402

BASE = HERE.parent
ITEM = re.compile(r'(?m)^(?=\d+\. \[)')
PL = re.compile(r'(?m)^   PL:[ \t]*(.*(?:\n   (?! *(?:JP|PL):).+)*)')


def read(source: Path) -> dict[str, str]:
    """Nazwa pliku -> treść; wchodzi do ZIP-ów w ZIP-ie."""
    out = {}

    def add(name, data):
        base = name.replace('\\', '/').split('/')[-1]
        if base.lower().endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    add(n, z.read(n))
        elif base.endswith('.md') and base not in ('README.md', 'spis-scen.md'):
            if base in out:
                raise SystemExit(f'Plik {base} jest w zwrotce dwa razy.')
            out[base] = data.decode('utf-8-sig').replace('\r\n', '\n')

    if source.is_dir():
        for p in sorted(source.rglob('*')):
            if p.is_file():
                add(p.name, p.read_bytes())
    else:
        add(source.name, source.read_bytes())
    if not out:
        raise SystemExit(f'Brak plików .md w {source}')
    return out


def items(text: str) -> tuple[str, list[str]]:
    head, *rest = ITEM.split(text)
    return head, rest


def jp(block: str) -> str:
    m = re.search(r'(?ms)^   JP:(.*?)(?=^   PL:|\Z)', block)
    return norm(m[1]) if m else ''


def pl(block: str) -> str:
    m = PL.search(block)
    return m[1].strip() if m else ''


def merge(name: str, new: str, old: str, fixes: dict, stat: dict) -> str:
    """Tekst zwrotki uzupełniony obecnym tłumaczeniem."""
    head, a = items(new)
    _, b = items(old)
    if len(a) != len(b) or any(jp(x) != jp(y) for x, y in zip(a, b)):
        bad = next((x.split('\n')[0] for x, y in zip(a, b) if jp(x) != jp(y)), f'{len(a)} elementów zamiast {len(b)}')
        raise SystemExit(f'{name}: zmieniona numeracja albo tekst JP ({bad}).')
    out = [head]
    for x, y in zip(a, b):
        mine, theirs = pl(y), pl(x)
        want = theirs or mine
        fix = fixes.get((name, jp(x)))
        if fix and norm(theirs) == norm(fix['bylo']):
            want = fix['jest']
            stat['poprawki'] += 1
        elif theirs and theirs != mine:
            stat['nowe' if not mine else 'zmienione'] += 1
        elif mine and not theirs:
            stat['z obecnego'] += 1
        if want != theirs:
            x = PL.sub(lambda m: '   PL: ' + want, x, count=1)
        out.append(x)
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--zwrotka', required=True, type=Path)
    ap.add_argument('--iso', required=True, help='oryginalne ISO (tylko do odczytu)')
    ap.add_argument('--root', type=Path, default=BASE / 'translations')
    a = ap.parse_args()
    now = newest(a.root)
    dst = a.root / f'pl{int(now.name[2:]) + 1}'
    if dst.exists():
        raise SystemExit(f'{dst} już istnieje.')
    current = {p.name: p for p in [*(now / 'sceny').glob('*.md'), *(now / 'widoki').glob('*.md')]}
    fixes = {(f['plik'], norm(f['jp'])): f for f in json.loads((BASE / 'translations/poprawki.json').read_text(encoding='utf-8'))}
    with zipfile.ZipFile(BASE / 'build/plik_dla_tlumacza/sceny.zip') as z:
        blank = {n: z.read(n).decode('utf-8') for n in z.namelist() if n not in ('spis-scen.md', '14-techniczne.md')}
    files, stats = {}, {}
    for name, text in read(a.zwrotka).items():
        old = current[name].read_text(encoding='utf-8') if name in current else blank.get(name)
        if name == '14-techniczne.md':
            continue
        if old is None:
            raise SystemExit(f'Nieznany plik w zwrotce: {name}')
        stats[name] = dict.fromkeys(('nowe', 'zmienione', 'z obecnego', 'poprawki'), 0)
        text = merge(name, text, old, fixes, stats[name])
        if name in current or any(pl(x) for x in items(text)[1]):
            files[name] = text
    for name, p in current.items():
        files.setdefault(name, p.read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory() as t:                  # najpierw wszystko na boku, potem jeden zapis
        work = Path(t) / 'pl'
        for name, text in files.items():
            sub = work / ('sceny' if name in blank else 'widoki')
            sub.mkdir(parents=True, exist_ok=True)
            (sub / name).write_text(text, encoding='utf-8', newline='\n')
        stage = Path(t) / 'STAGE.BIN'
        stage.write_bytes(disc.Disc(a.iso).read('DATA/STAGE.BIN'))
        plan, report = build_pl1_plan.build(stage, work / 'sceny', BASE / 'docs/CHRONOLOGIA_Z.md')
        plan['return'] = report['return'] = dst.name.upper()
        dst.mkdir()
        for p in sorted(work.rglob('*.md')):
            q = dst / p.relative_to(work)
            q.parent.mkdir(exist_ok=True)
            q.write_bytes(p.read_bytes())
    dump = dict(ensure_ascii=False, indent=1)
    (dst / 'patch-plan.json').write_text(json.dumps(plan, **dump), encoding='utf-8')
    todo = [q for q in report['quarantine'] if q.get('pl')]
    (dst / 'raport-importu.json').write_text(json.dumps(dict(pliki=stats, liczby=plan['stats'], do_poprawy=todo), **dump), encoding='utf-8')
    for n, s in stats.items():
        print(f"  {n}: {', '.join(f'{k} {v}' for k, v in s.items() if v) or 'bez zmian'}")
    print(f"[OK] {dst}: {plan['stats']['planned']} kwestii w planie, do poprawy: {len(todo)}")
    for q in todo[:20]:
        print(f"   - {q['file']} scena {q['scene']} element {q['element']}: {q['reason']}")


if __name__ == '__main__':
    main()
