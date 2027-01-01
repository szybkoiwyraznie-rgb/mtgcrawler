#!/usr/bin/env python3
"""ZIP the SRW Z 4K upscaler (hd/) plus the slim starter pack.

    python tools/build_hd_zip.py                 # -> build/release/srw-z-hd-v1.4.zip
    python tools/build_hd_zip.py --out FOLDER --version 1.4

Tracked `hd/` (tools, katalog, modele) ląduje pod `SRW_Z_HD/`. Opcjonalnie
`local/paczka_startowa/` — tylko 6 unikalnych PNG, których upscaler nie zrobi.
`podglad/` i zdublowane portrety/mechy nigdy nie wchodzą do ZIP-a.
"""
from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
HD = BASE / 'hd'
STARTER = BASE / 'local' / 'paczka_startowa'
VERSION = '1.4'
ROOT_FOLDER = 'SRW_Z_HD'
SKIP_PARTS = {'__pycache__', 'podglad'}
SKIP_SUFFIX = {'.pyc', '.iso', '.ISO', '.chd', '.img', '.jpg', '.jpeg'}
# Tekstury, których URUCHOM_HD.bat nie wyprodukuje (efekty ze zrzutów / nietypowe).
STARTER_KEEP = frozenset({
    '348abb38caf4d4b0-d39dce73c5a902d4-00006693.png',
    '5d73c3644e498ab0-9c303f37e7f59adf-00006253.png',
    '82edb0699704ebff-b0bf8f6cfdc9903b-00006253.png',
    '894a0a48d762816-1a27af2bd3096fc4-00006253.png',
    'aba467f45f5fd832-ca64475cce8ab68e-00006253.png',
    'bdbaf71a1117124f-1f7d1c241f56aa1b-00006253.png',
})


def _hd_files() -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    if not HD.is_dir():
        raise SystemExit(f'brak katalogu HD: {HD}')
    for path in sorted(p for p in HD.rglob('*') if p.is_file()):
        if SKIP_PARTS & set(path.parts) or path.suffix in SKIP_SUFFIX:
            continue
        if path.suffix.lower() == '.png':
            raise SystemExit(f'tekstura gry nie może leżeć w hd/: {path}')
        rel = path.relative_to(HD).as_posix()
        out[f'{ROOT_FOLDER}/{rel}'] = path.read_bytes()
    if f'{ROOT_FOLDER}/URUCHOM_HD.bat' not in out or f'{ROOT_FOLDER}/CZYTAJ_TO.txt' not in out:
        raise SystemExit('paczka HD musi zawierać URUCHOM_HD.bat i CZYTAJ_TO.txt')
    if f'{ROOT_FOLDER}/dane/katalog.json' not in out:
        raise SystemExit('paczka HD musi zawierać dane/katalog.json')
    return out


def _starter_files() -> dict[str, bytes]:
    if not STARTER.is_dir():
        return {}
    out: dict[str, bytes] = {}
    found: set[str] = set()
    for path in sorted(p for p in STARTER.rglob('*') if p.is_file()):
        if 'podglad' in path.parts:
            continue
        if path.suffix.lower() != '.png':
            continue
        if path.name not in STARTER_KEEP:
            raise SystemExit(
                'paczka_startowa ma zbędną teksturę (upscaler i tak ją zrobi): ' + path.name)
        found.add(path.name)
        out[f'{ROOT_FOLDER}/paczka_startowa/ze_zrzutow/{path.name}'] = path.read_bytes()
    missing = STARTER_KEEP - found
    if found and missing:
        raise SystemExit('paczka_startowa niepełna, brak: ' + ', '.join(sorted(missing)))
    if found != STARTER_KEEP and found:
        raise SystemExit('paczka_startowa ma inną liczbę plików niż 6 unikalnych')
    return out


def files() -> dict[str, bytes]:
    out = _hd_files()
    starter = _starter_files()
    overlap = set(out) & set(starter)
    if overlap:
        raise SystemExit('kolizja ścieżek HD i paczka_startowa: ' + ', '.join(sorted(overlap)))
    out.update(starter)
    if any('podglad' in n.replace('\\', '/').split('/') for n in out):
        raise SystemExit('podglad nie może trafić do paczki')
    return out


def write_zip(dst: Path, members: dict[str, bytes]) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        raise SystemExit(f'{dst} już istnieje; podaj nowy numer wersji (--version).')
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in members.items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)
        bad = z.testzip()
        if bad is not None:
            raise SystemExit(f'ZIP CRC: {bad}')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=BASE / 'build/release', type=Path)
    ap.add_argument('--version', default=VERSION)
    ap.add_argument('--require-starter', action='store_true',
                    help='przerwij, gdy brak kompletnej paczka_startowa (6 PNG)')
    a = ap.parse_args()
    members = files()
    starter_count = sum(1 for n in members if n.endswith('.png'))
    if a.require_starter and starter_count != len(STARTER_KEEP):
        raise SystemExit('brak kompletnej paczka_startowa w local/')
    dst = a.out / f'srw-z-hd-v{a.version}.zip'
    write_zip(dst, members)
    digest = hashlib.sha256(dst.read_bytes()).hexdigest()
    (a.out / 'SHA256SUMS.txt').write_text(f'{digest}  {dst.name}\n', encoding='ascii')
    print(f'{dst}\n{dst.stat().st_size} B, SHA-256 {digest}, plików {len(members)}, PNG {starter_count}')


if __name__ == '__main__':
    main()
