@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==============================================
echo  SRW Z PL - Patch translacji (dialogi + sceny)
echo ==============================================
echo.

set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo Nie znalezlem Pythona. Zainstaluj Python 3.10+ z https://www.python.org/downloads/
  echo ^(zaznacz "Add python.exe to PATH"^), potem uruchom ten plik jeszcze raz.
  pause
  exit /b 1
)

echo 1. Wskaz folder z plikami MD (sceny.zip rozpakowane):
set MDDIR=
set /p MDDIR=  ^>
if not defined MDDIR (
  echo Brak folderu z plikami MD.
  pause
  exit /b 1
)

echo.
echo 2. Wskaz oryginalne ISO SRW Z (SLPS-25887):
set ISO=
set /p ISO=  ^>
if not defined ISO (
  echo Brak ISO.
  pause
  exit /b 1
)

echo.
echo 3. Przetwarzanie plikow MD na JSON...
%PY% "%~dp0..\tools\apply_pl_translation.py" --md-dir "%MDDIR%" --iso "%ISO%" --stage-bin "%~dp0..\local\inputs\data\stage.bin" --json-out "%~dp0translation.json" --no-apply

if errorlevel 1 (
  echo.
  echo BLAD: przetwarzanie zmarlo.
  pause
  exit /b 1
)

echo.
echo 4. Sprawdzanie i wstrzykiwanie do ISO...
%PY% "%~dp0..\vendor\retro-trans\tools\apply_script.py" "%ISO%" "%~dp0translation.json" --write

if errorlevel 1 (
  echo.
  echo BLAD: apply_script.py zmarl. Zobacz komunikaty powyzej.
  pause
  exit /b 1
)

echo.
echo 5. Weryfikacja wskaźnikow...
%PY% "%~dp0..\vendor\retro-trans\tools\verify_pointers.py" "%ISO%" --min 85

if errorlevel 1 (
  echo.
  echo UWAGA: verify_pointers.py wykryl problemy. Zobacz komunikaty powyzej.
  echo ISO moze byc uszkodzone - zaleca sie przetestowanie w PCSX2.
) else (
  echo.
  echo OK: weryfikacja przejsla.
)

echo.
echo ==============================================
echo  Gotowe. Uruchom nowa gre z patchowanego ISO w PCSX2.
echo  Pamietaj o zrobieniu backupu ISO przed patchowaniem.
echo ==============================================
echo.
pause
