#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the self-contained SRW Z PL patcher deliverable (OE/Y style).

One folder, double-click: the owner drops in her original SRW Z ISO, the
patcher writes a Polish ISO next to it, verifies the readback, and reports.
Nothing outside this folder is needed — the Python toolkit is vendored
under ``narzedzia/`` and the patcher uses only the standard library (no
``pip install``, no network).

Structure (mirrors the SRW Y / OE patcher conventions):

    SRW_Z_PATCHER/
      PATCHER.bat          double-click entry; launches PATCHER.ps1
      PATCHER.ps1          locates the ISO, runs the patcher, logs to Desktop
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

GAME_DEFAULT = r'D:\Games\SUPER ROBOT WARS Z'

# The local Python modules the patcher closure needs (computed from the
# import graph of build_z_patch.py; see tests for the exact list).
TOOLS_MODULES = (
    'build_z_patch.py', 'apply_pl_translation.py', 'apply_pl_robots.py',
    'compdata_surface.py', 'compdata_pool.py', 'srvc_surface.py',
    'mapname_surface.py', 'hsfc_surface.py', 'zkn_surface.py',
    'elf_surface.py', 'kw_surface.py', 'pros_surface.py',
    'compdata_index.py', 'iso9660.py',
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
if not exist "%~dp0PATCHER.ps1" (
  echo BLAD: brak pliku PATCHER.ps1 obok tego skryptu.
  echo Rozpakuj caly folder, nie kopiuj samego PATCHER.bat.
  echo.
  pause
  exit /b 1
)
set "TRYB=@@TRYB@@"
set "ISO=%~1"
if /i "%~1"=="sprawdz" (
  set "TRYB=sprawdz"
  set "ISO="
)
if /i "%~1"=="cofnij" (
  set "TRYB=cofnij"
  set "ISO="
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath '%~dp0' -Recurse -File | Unblock-File -ErrorAction SilentlyContinue"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0PATCHER.ps1" -Tryb "%TRYB%" -Iso "%ISO%"
set "KOD=%ERRORLEVEL%"
if not "%KOD%"=="0" (
  echo.
  echo Patcher zakonczyl sie kodem %KOD%. Szczegoly: RAPORT_PATCHERA.txt na Pulpicie.
)
echo.
pause
exit /b %KOD%
:fail
echo BLAD: wystapil problem z uruchomieniem patchera.
pause
exit /b 1
'''

PS1 = r'''# PATCHER do SUPER ROBOT WARS Z — przeksztalca oryginalny ISO na polski ISO.
# Uruchamiaj przez PATCHER.bat (instalacja) albo PATCHER.bat sprawdz (tylko audyt).
# Patcher nigdy nie zmienia oryginalnego ISO — zawsze pisze osobny, nowy plik.
param(
    [string]$Tryb = 'instaluj',
    [string]$Iso = ''
)
$ErrorActionPreference = 'Stop'

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$manifestPath = Join-Path $here 'MANIFEST.txt'
$logPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'RAPORT_PATCHERA.txt'
$pathFile = Join-Path $here 'sciezka.txt'
$planPath = Join-Path $here 'plan\patch-plan.json'
$mdDir = Join-Path $here 'widoki'
$patcher = Join-Path $here 'narzedzia\tools\build_z_patch.py'
$defaultGame = '@@GAME@@'

function Write-Log {
    param([string]$Text)
    Write-Host $Text
    Add-Content -Path $logPath -Value $Text -Encoding UTF8
}

function Read-Manifest {
    if (-not (Test-Path -LiteralPath $manifestPath)) {
        throw ('Brak pliku MANIFEST.txt w ' + $here)
    }
    $rows = @()
    foreach ($line in (Get-Content -LiteralPath $manifestPath -Encoding UTF8)) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith('#')) { continue }
        $parts = $t.Split('|')
        if ($parts.Count -ne 2) { throw ('MANIFEST.txt: zly wiersz: ' + $t) }
        $rows += [pscustomobject]@{ Name = $parts[0]; Sha = $parts[1] }
    }
    if ($rows.Count -eq 0) { throw 'MANIFEST.txt jest pusty' }
    return $rows
}

function Verify-Package {
    param($Rows)
    $bad = 0
    foreach ($row in $Rows) {
        $rel = $row.Name
        $full = Join-Path $here $rel
        if (-not (Test-Path -LiteralPath $full)) {
            Write-Log ('PAKIE: brak pliku ' + $rel)
            $bad++
            continue
        }
        $cur = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLower()
        if ($cur -ne $row.Sha) {
            Write-Log ('PAKIE: zla suma kontrolna ' + $rel)
            $bad++
        }
    }
    if ($bad -gt 0) { throw ('Pakiet jest uszkodzony: ' + $bad + ' plik(ow) złych. Rozpakuj ponownie.') }
    Write-Log ('Pakiet sprawdzony: ' + $Rows.Count + ' plik(ow), sumy kontrolne OK.')
}

function Find-Python {
    if (Test-Path -LiteralPath (Join-Path $here 'narzedzia\.venv\Scripts\python.exe')) {
        return (Join-Path $here 'narzedzia\.venv\Scripts\python.exe')
    }
    $cands = @('py -3', 'python')
    foreach ($c in $cands) {
        $ok = & $c -c "import sys; assert sys.version_info >= (3,10)" 2>$null
        if ($LASTEXITCODE -eq 0) { return ($c -split ' ')[0] }
    }
    return ''
}

function Find-Iso {
    param([string]$Hint)
    $candidates = @()
    if ($Hint -ne '') {
        if (Test-Path -LiteralPath $Hint) {
            if ((Get-Item -LiteralPath $Hint).PSIsContainer) {
                $candidates += (Join-Path $Hint 'SLPS_258.87.iso')
                $candidates += (Join-Path $Hint 'SLPS_258.87')
                $candidates += (Join-Path $Hint '*.iso')
            } else {
                $candidates += $Hint
            }
        }
    }
    if (Test-Path -LiteralPath $pathFile) {
        $saved = (Get-Content -LiteralPath $pathFile -TotalCount 1)
        if ($saved) { $candidates += $saved.Trim() }
    }
    foreach ($root in @($defaultGame, 'Games\SUPER ROBOT WARS Z')) {
        $candidates += (Join-Path $root 'SLPS_258.87.iso')
        $candidates += (Join-Path $root '*.iso')
    }
    foreach ($candidate in $candidates) {
        foreach ($found in @(Get-ChildItem -LiteralPath $candidate -ErrorAction SilentlyContinue)) {
            if (-not $found.PSIsContainer) { return $found.FullName }
        }
    }
    return ''
}

function Ask-Iso {
    Write-Host ''
    Write-Host 'Nie znalazlem oryginalnego ISO gry. Wpisz cala sciezke do pliku'
    Write-Host 'SLPS_258.87.iso (albo przeciagnij ten plik na PATCHER.bat).'
    for ($i = 0; $i -lt 3; $i++) {
        $answer = Read-Host 'Sciezka'
        if (-not $answer) { continue }
        $answer = $answer.Trim().Trim('"')
        if (Test-Path -LiteralPath $answer) { return $answer }
        Write-Host 'To nie jest plik ISO — sprawdz sciezke.'
    }
    return ''
}

function Invoke-Patcher {
    param([string]$Python, [string]$IsoPath, [switch]$DryRun)
    $out = [System.IO.Path]::ChangeExtension($IsoPath, $null) + '_PL.iso'
    $out = $out + '.iso'
    $report = Join-Path $here 'RAPORT_BUDOWANIA.json'
    $pyArgs = @($patcher, '--iso', $IsoPath, '--plan', $planPath, '--md-dir', $mdDir,
                '--out', $out, '--report', $report)
    if ($DryRun) { $pyArgs += '--dry-run' }
    Write-Log ('Uruchamianie patchera: ' + ($pyArgs -join ' '))
    & $Python @pyArgs
    return $LASTEXITCODE
}

# --- main ----------------------------------------------------------------
$rows = Read-Manifest
Verify-Package $rows

$py = Find-Python
if (-not $py) {
    Write-Log 'BLAD: potrzebny Python 3.10 lub nowszy z https://www.python.org/downloads/'
    Write-Log 'Zainstaluj Pythona i uruchom ten plik ponownie.'
    exit 1
}

if ($Tryb -eq 'cofnij') {
    Write-Log 'Tryb cofnij: oryginalne ISO nie bylo zmieniane przez patchera.'
    Write-Log 'Usun wygenerowany plik *_PL.iso, aby powroci do oryginalnej gry.'
    exit 0
}

if (-not (Test-Path -LiteralPath $planPath)) {
    Write-Log ('BLAD: brak planu ' + $planPath)
    exit 1
}
if (-not (Test-Path -LiteralPath $patcher)) {
    Write-Log ('BLAD: brak patchera ' + $patcher)
    exit 1
}

$iso = Find-Iso $Iso
if (-not $iso) { $iso = Ask-Iso }
if (-not $iso) {
    Write-Log 'BLAD: nie znaleziono oryginalnego ISO.'
    exit 1
}
Write-Log ('Ustanowiono oryginalne ISO: ' + $iso)
# remember the ISO for next time
$iso | Out-File -LiteralPath $pathFile -Encoding UTF8

$dry = [bool]($Tryb -eq 'sprawdz')
$code = Invoke-Patcher -Python $py -IsoPath $iso -DryRun:$dry
if ($code -eq 0) {
    Write-Log 'Patcher zakończył się sukcesem.'
} else {
    Write-Log ('Patcher zakończył się kodem ' + $code + '. Sprawdź RAPORT_BUDOWANIA.json.')
}
exit $code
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
2. Zlokalizowaj oryginalne ISO. Możesz:
   * przeciągnąć plik `SLPS_258.87.iso` na `PATCHER.bat`, albo
   * uruchomić `PATCHER.bat` i wpisać pełną ścieżkę do ISO, albo
   * umieścić ISO w `D:\Games\SUPER ROBOT WARS Z` (lub w folderze
     zdefiniowanym w `PATCHER.ps1`).
3. `PATCHER.bat` znajdzie ISO, uruchamia patchera i pisze
   `SLPS_258.87_PL.iso` obok oryginału.

## Tryby

* `PATCHER.bat` — pełna instalacja (pisze patched ISO).
* `PATCHER.bat sprawdz` — tylko audyt (`--dry-run`): oblicza wszystko,
  ale nie pisze ISO. Sprawdź `RAPORT_BUDOWANIA.json`.
* `PATCHER.bat cofnij` — patrz poniżej.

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

Wszystkie zapisy są bezpieczne dla budżetu bajtów: zbyt długie tłumaczenia
są odrzucane (nie przepisywane), a wiersze, które nie pasują do oryginalnej
japońskiej, trafiają do `RAPORT_BUDOWANIA.json`. Patcher nie przypuszcza
tekstu, żeby zapakować zapas — brak polskiego dla danego miejsca pozostaje
puste.

## Weryfikacja

* Każda zmiana jest odczytywana z powrotem (readback) po zapisaniu.
* `MANIFEST.txt` przechowuje SHA-256 każdego pliku w pakiecie; patcher
  sprawdza sumy przed startem.
* Pełny raport: `RAPORT_BUDOWANIA.json` (w folderze patchera) oraz
  `RAPORT_PATCHERA.txt` (na pulpicie).

## Powrót do oryginału

Oryginalne ISO **nigdy** nie jest zmieniane. Aby cofnąć, po prostu
usuń wygenerowany plik `*_PL.iso`. `PATCHER.bat cofnij` poinformuje o tym
i nie niczego nie usuwa.

## Pliki w pakiecie

* `PATCHER.bat` / `PATCHER.ps1` — wykonanie (double-click).
* `plan/patch-plan.json` — plan przetłumaczenia (24 863 wierszy).
* `widoki/*.md` — polskie teksty zwrócenie tłumacza.
* `narzedzia/tools/` — `build_z_patch.py` + pisarze powierzchni.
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

    # 3. launchers
    (root / 'PATCHER.bat').write_text(
        BAT.replace('@@TRYB@@', 'instaluj').replace('@@GAME@@', GAME_DEFAULT),
        encoding='utf-8', newline='\r\n')
    (root / 'PATCHER.ps1').write_text(
        PS1.replace('@@GAME@@', GAME_DEFAULT),
        encoding='utf-8-sig', newline='\r\n')  # BOM for PowerShell 5.1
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
