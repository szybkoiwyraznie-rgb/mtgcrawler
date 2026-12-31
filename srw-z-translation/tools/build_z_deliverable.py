#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[Historia: zastąpione przez srwz_build.py, build_patcher_zip.py i build_czytanki.py, zob. docs/PATCHER.md]

Build the self-contained SRW Z PL patcher deliverable (OE/Y style).

One folder, double-click: the owner drops in her original SRW Z ISO, the
patcher writes a Polish ISO next to it, verifies the readback, and reports.
Nothing outside this folder is needed — the Python toolkit is vendored
under ``narzedzia/`` and the patcher uses only the standard library (no
``pip install``, no network).

Structure (mirrors the SRW Y / OE patcher conventions):

    SRW_Z_PATCHER/
      PATCHER.bat          double-click; opens a native ISO chooser (no typed path)
      README.md            how to use, what each surface does
      MANIFEST.txt         SHA-256 of every file in the package (integrity)
      plan/patch-plan.json the Z_PL2 translation plan (24,863 rows)
      widoki/*.md          the returned view MD files (the Polish text)
      narzedzia/tools/     build_z_patch.py + all surface writers (stdlib only)
      narzedzia/vendor/    the vendored Retro-trans readers/writers

Unlike the Y patcher (which installs files into a game folder), the Z
patcher is ISO-in / ISO-out: it never touches the original image, it
writes one new ISO via the byte-budget-safe in-place writers + a repack
of the changed members (``iso_pack.patch_iso``). ``--dry-run`` computes
everything and writes only the report.

    python3 tools/build_z_deliverable.py --zip build/SRW_Z_PATCHER.zip
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TOOLS = HERE / 'tools'
VENDOR = HERE / 'vendor' / 'retro-trans' / 'tools'
TRANS = HERE / 'translations' / 'pl2'
PLAN = TRANS / 'patch-plan.json'
WIDOKI = TRANS / 'widoki'
BUILD = HERE / 'build' / 'patcher'

# The local Python modules the patcher closure needs (computed from the
# import graph of build_z_patch.py; see tests for the exact list).
TOOLS_MODULES = (
    'build_z_patch.py', 'apply_pl_translation.py', 'apply_pl_robots.py',
    'compdata_surface.py', 'compdata_pool.py', 'srvc_surface.py',
    'mapname_surface.py', 'hsfc_surface.py', 'zkn_surface.py',
    'elf_surface.py', 'kw_surface.py', 'pros_surface.py',
    'compdata_index.py', 'iso9660.py', 'pick_path.py',
)
#: non-Python data the patcher closure loads at import time
TOOLS_DATA = (
    'pl_font_codes.json',
)
VENDOR_MODULES = (
    'banlz.py', 'iso_pack.py', 'pool.py', 'rewrap_dialogue.py',
    'srvc.py', 'zkn.py',
)

BAT = r'''@echo off
setlocal
cd /d "%~dp0" || goto fail
title SUPER ROBOT WARS Z - polska wersja
if not defined SRW_KEEP_WINDOW set "SRW_KEEP_WINDOW=1" & cmd /c "%~f0" %* & exit /b

echo  ============================================
echo   Super Robot Wars Z - Polish Translation
echo   One-Click Patcher
echo  ============================================
echo.
echo  The original ISO is never modified. A new, patched
echo  ISO ( SLPS_258.87_PL.iso ) is written into output\.
echo.

rem ===== Python =====
set "PY="
py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo  [X] No Python 3.10+. Install from https://www.python.org/downloads/
  echo      and check "Add python.exe to PATH", then run this file again.
  goto finish
)
echo  [OK] Python found.

if not exist "narzedzia\tools\build_z_patch.py" (
  echo  [X] Missing narzedzia\tools\build_z_patch.py - unpack the whole folder.
  goto finish
)
if not exist "plan\patch-plan.json" (
  echo  [X] Missing plan\patch-plan.json - unpack the whole folder.
  goto finish
)

rem ===== ISO picker (native chooser window, no typed path) =====
echo.
echo  Select your game ISO (SUPER ROBOT WARS Z, SLPS_258.87.iso)...
echo  The file is only READ; it is never changed.
%PY% "narzedzia\tools\pick_path.py" iso --out "chosen_iso.txt" --title "Wybierz swoje ISO SUPER ROBOT WARS Z - plik jest tylko czytany"
if not exist "chosen_iso.txt" (
  echo  [X] No ISO selected.
  goto finish
)
set "ISOFILE="
set /p "ISOFILE=" < "chosen_iso.txt"
del "chosen_iso.txt" >nul 2>&1
if not defined ISOFILE (
  echo  [X] No ISO selected.
  goto finish
)
echo  [OK] ISO: %ISOFILE%

rem ===== Build =====
if not exist "output" mkdir "output"
echo.
echo  ============================================
echo   Building Polish patch...
echo  ============================================
echo.
%PY% "narzedzia\tools\build_z_patch.py" --iso "%ISOFILE%" --plan "plan\patch-plan.json" --md-dir "widoki" --out "output\SLPS_258.87_PL.iso" --report "output\RAPORT_BUDOWANIA.json"
if errorlevel 1 (
  echo.
  echo  [X] Build FAILED. See output\RAPORT_BUDOWANIA.json.
  goto finish
)

rem ===== Done =====
echo.
echo  ============================================
echo   BUILD COMPLETE!
echo  ============================================
echo.
if exist "output\SLPS_258.87_PL.iso"    echo  - SLPS_258.87_PL.iso     (load in PPSSPP / PCSX2)
if exist "output\RAPORT_BUDOWANIA.json" echo  - RAPORT_BUDOWANIA.json
echo.
echo  Rows the patcher refused (too long for the slot, JP not in the
echo  game, unreadable) stay in Japanese on purpose - nothing is guessed.

:finish
echo.
echo  Press any key to close.
pause >nul
exit /b 0
:fail
echo  [X] Could not start.
pause >nul
exit /b 1
'''


README = r'''# SUPER ROBOT WARS Z — samowystarczalny polski patcher

Ten folder przekształca **oryginalne ISO** gry SUPER ROBOT WARS Z
(`SLPS_258.87.iso`) w polską wersję. Patcher nigdy nie zmienia
oryginalnego pliku — zawsze pisze nowy, osobny ISO.

## Co potrzebujesz

* oryginalne ISO gry (`SLPS_258.87.iso`),
* Python 3.10 lub nowszy (tylko do uruchomienia patchera — brak
  pakietów do instalowania, brak dostępu do sieci).

## Uruchomienie

1. Rozpakuj folder `SRW_Z_PATCHER` na dysk.
2. Klikaj dwukrotnie `PATCHER.bat`. Otworzy się **okno wyboru pliku**
   (jak w patcherze SRW OE) — wybierz swoje oryginalne `SLPS_258.87.iso`.
   Nie musisz wpisywać ścieżki z palca.
3. Patcher zapisuje polską wersję jako `output\SLPS_258.87_PL.iso`.

> Oryginalne ISO jest **tylko czytane**, nigdy nie zmieniane. Patcher pisze
> nowy, osobny plik.

## Co robi patcher (powierzchnie tekstu)

Patcher zapisuje polski tekst do 9 powierzchni, żadna nie zmienia logiki
gry — tylko dane tekstowe:

| Członek ISO              | Powierzchnia                  |
|--------------------------|-------------------------------|
| `DATA/STAGE.BIN`         | scenariusz fabularny (scenariusze) |
| `DATA/COMPDATA.BN`       | nazwy/tytuły/opisy, pool UI   |
| `BTL/SRVC.BIN` + `SRVC.SEG` | cytaty bitewne             |
| `MAP/MAPNAME.BIN`        | nazwy map                      |
| `DATA/HSFC.BIN`          | synopsy etapów                 |
| `SLPS_258.87`            | napisy ELF bootowego           |
| `DATA/MTVZKNPT.BIN`      | postacie (encyklopedia)         |
| `DATA/MTVZKNKW.BIN`      | terminy i źródła (encyklopedia) |
| `DATA/MTV_PROS.BIN`      | narrator prologu               |

Wszystkie zapisy są bezpieczne dla budżetu bajtów: polski tekst, który
nie zmieści się w polu (zbyt dłuższy o kilka bajtów), albo którego
japońskie źródło nie jest w grze, jest **odrzucany** (nie przepisywany).
Nie zgaduje się tekstu, nie przepakowuje się struktury gry. Wiersze, które
patcher odrzucił, trafiają do `RAPORT_BUDOWANIA.json` — tam widnieją
japońskie, również w grze.

## Weryfikacja

* Każda zmiana jest odczytywana z powrotem (readback) po zapisaniu.
* `MANIFEST.txt` przechowuje SHA-256 każdego pliku w pakiecie.
* Pełny raport: `output\RAPORT_BUDOWANIA.json` (w folderze patchera).

## Powrót do oryginału

Oryginalne ISO **nigdy** nie jest zmieniane. Aby cofnąć, po prostu
usuń wygenerowany plik `output\SLPS_258.87_PL.iso`.

## Pliki w pakiecie

* `PATCHER.bat` — wykonanie (double-click, okno wyboru ISO).
* `plan/patch-plan.json` — plan przetłumaczenia (24 863 wierszy).
* `widoki/*.md` — polskie teksty zwrócenie tłumacza.
* `narzedzia/tools/` — `build_z_patch.py`, `pick_path.py` + pisarze
  powierzchni.
* `narzedzia/vendor/` — wzięte z siebie narzędzia Retro-trans
  (czytelnicy i repaktoryzator ISO).
* `MANIFEST.txt` — SHA-256 każdego pliku.
'''


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(root: Path, files: list[str]) -> None:
    lines = ['# SHA-256 każdego pliku w pakiecie SRW_Z_PATCHER.',
             '# Format: <wzór-przeciwstawny>|<suma SHA-256>', '']
    for rel in files:
        lines.append(f'{rel}|{sha256(root / rel)}')
    (root / 'MANIFEST.txt').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8')


def build_package(out_dir: Path) -> Path:
    root = out_dir / 'SRW_Z_PATCHER'
    if root.exists():
        shutil.rmtree(root)
    (root / 'plan').mkdir(parents=True)
    (root / 'widoki').mkdir(parents=True)
    tools_dir = root / 'narzedzia' / 'tools'
    vendor_dir = root / 'narzedzia' / 'vendor' / 'retro-trans' / 'tools'
    tools_dir.mkdir(parents=True)
    vendor_dir.mkdir(parents=True)

    # 1. toolkit (stdlib only)
    for m in TOOLS_MODULES:
        shutil.copy2(TOOLS / m, tools_dir / m)
    for m in TOOLS_DATA:
        shutil.copy2(TOOLS / m, tools_dir / m)
    for m in VENDOR_MODULES:
        shutil.copy2(VENDOR / m, vendor_dir / m)

    # 2. translation plan + view MDs
    shutil.copy2(PLAN, root / 'plan' / 'patch-plan.json')
    for md in sorted(WIDOKI.glob('*.md')):
        shutil.copy2(md, root / 'widoki' / md.name)

    # 3. launcher (double-click; opens a native ISO chooser, no typed path)
    (root / 'PATCHER.bat').write_text(
        BAT, encoding='utf-8', newline='\r\n')
    (root / 'README.md').write_text(README, encoding='utf-8', newline='\n')

    # 4. manifest over every file in the package
    files = []
    for p in sorted(root.rglob('*')):
        if p.is_file():
            files.append(p.relative_to(root).as_posix())
    write_manifest(root, files)
    files.append('MANIFEST.txt')
    return root


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out-dir', type=Path, default=BUILD)
    ap.add_argument('--zip', type=Path, default=None,
                    help='optional path to zip the package into')
    args = ap.parse_args()
    root = build_package(args.out_dir)
    files = [p.relative_to(root).as_posix()
             for p in sorted(root.rglob('*')) if p.is_file()]
    print(f'Package: {root}')
    print(f'Files: {len(files)}')
    if args.zip:
        with zipfile.ZipFile(args.zip, 'w', zipfile.ZIP_DEFLATED) as zf:
            for rel in files:
                zf.write(root / rel, f'SRW_Z_PATCHER/{rel}')
        print(f'ZIP: {args.zip}')
    return 0


if __name__ == '__main__':
    main()
