#!/usr/bin/env python3
"""Generator samodzielnej paczki patchera SRW Z (układ jak w patcherze SRW OE).

    python tools/build_patcher_zip.py                 # -> build/release/srw-z-translation-pl-v1.0.zip
    python tools/build_patcher_zip.py --out FOLDER --version 1.1

Zawartość:
  PATCH.bat                  dwuklik: okno wyboru ISO, wynik w output\\
  CZYTAJ_TO.txt              instrukcja (README_DIST_PL.md)
  translation/               plan dialogów i pliki z polskimi tekstami
  tools/, vendor/            sam kod potrzebny do budowy (tylko biblioteka standardowa)
  MANIFEST.txt               SHA-256 każdego pliku paczki

Paczka nie zawiera plików gry. Domknięcie modułów liczymy z importów, więc nowy
moduł trafia do paczki sam. Ten sam stan repozytorium daje ten sam bajtowo ZIP.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TOOLS, VENDOR = BASE / 'tools', BASE / 'vendor/retro-trans/tools'
sys.path.insert(0, str(TOOLS))

from srwz_views import newest                                         # noqa: E402

TEXTS = newest(BASE / 'translations')
ENTRY = ('srwz_build', 'pick_path')
BY_PATH = ('patch_renderer', 'patch_hwfont')       # ładowane po ścieżce w srwz_font.py
GAME = {'.iso', '.bin', '.bn', '.elf', '.ps2', '.p2s', '.chd', '.png'}


def closure() -> list[Path]:
    found, queue = {}, list(ENTRY + BY_PATH)
    while queue:
        name = queue.pop()
        path = next((d / f'{name}.py' for d in (TOOLS, VENDOR) if (d / f'{name}.py').exists()), None)
        if name in found or not path:
            continue
        found[name] = path
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                queue += [a.name.split('.')[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                queue.append(node.module.split('.')[0])
    return sorted(found.values())


def files(version: str) -> dict[str, bytes]:
    out = {'PATCH.bat': (BASE / 'PATCH_PL.bat').read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')}
    text = (BASE / 'README_DIST_PL.md').read_text(encoding='utf-8').replace('{WERSJA}', version)
    out['CZYTAJ_TO.txt'] = b'\xef\xbb\xbf' + text.replace('\n', '\r\n').encode()
    for p in closure():
        out[p.relative_to(BASE).as_posix()] = p.read_bytes().replace(b'\r\n', b'\n')
    out['vendor/retro-trans/LICENSE'] = (BASE / 'vendor/retro-trans/LICENSE').read_bytes()
    out['tools/srwz_atlas_pl.bin'] = (TOOLS / 'srwz_atlas_pl.bin').read_bytes()
    out['translation/patch-plan.json'] = (TEXTS / 'patch-plan.json').read_bytes()
    for p in sorted((TEXTS / 'widoki').glob('*.md')):
        out[f'translation/widoki/{p.name}'] = p.read_bytes()
    bad = [n for n in out if Path(n).suffix.lower() in GAME and n != 'tools/srwz_atlas_pl.bin']
    if bad:
        raise SystemExit(f'Pliki gry nie mogą trafić do paczki: {bad}')
    out['MANIFEST.txt'] = ''.join(f'{hashlib.sha256(d).hexdigest()}  {n}\n' for n, d in sorted(out.items())).encode()
    return out


def main() -> None:
    from srwz_build import VERSION
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=BASE / 'build/release', type=Path)
    ap.add_argument('--version', default=VERSION)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    dst = a.out / f'srw-z-translation-pl-v{a.version}.zip'
    if dst.exists():
        raise SystemExit(f'{dst} już istnieje; podaj nowy numer wersji (--version).')
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in files(a.version).items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)
    print(f'{dst}\n{dst.stat().st_size} B, SHA-256 {hashlib.sha256(dst.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
