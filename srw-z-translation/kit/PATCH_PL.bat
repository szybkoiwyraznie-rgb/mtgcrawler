@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==============================================
echo  SRW Z PL - Patch translacji dialogow (sceny)
echo  Oryginalne ISO NIE jest modyfikowane:
echo  powstaje kopia *_PL z polskim tekstem.
echo ==============================================
echo.

set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo Nie znaleziono Pythona. Zainstaluj Python 3.10+ z https://www.python.org/downloads/
  echo ^(zaznacz "Add python.exe to PATH"^), potem uruchom ten plik jeszcze raz.
  pause
  exit /b 1
)

echo Wskaz oryginalne ISO SRW Z ^(SLPS-25887^):
set ISO=
set /p ISO=  ^>
if not defined ISO (
  echo Brak ISO.
  pause
  exit /b 1
)
set ISO=%ISO:"=%

echo.
echo Wskaz folder z wypelnionymi plikami MD z sceny.zip ^(po PL:^):
set MD_DIR=
set /p MD_DIR=  ^>
if not defined MD_DIR (
  echo Brak folderu MD.
  pause
  exit /b 1
)
set MD_DIR=%MD_DIR:"=%

for %%a in ("%ISO%") do set OUT=%%~da%%~na_PL%%~xa
echo.
echo Kopia wynikowa: %OUT%
copy /Y "%ISO%" "%OUT%" >nul
if errorlevel 1 (
  echo BLAD: nie udalo sie skopiowac ISO.
  pause
  exit /b 1
)

echo.
echo 1. Przetwarzanie MD na JSON z walidacja kubełka 3x34 i slotow...
%PY% "%~dp0..\tools\apply_pl_translation.py" --md-dir "%MD_DIR%" --iso "%OUT%" --json-out "%~dp0translation.json"
if errorlevel 1 (
  echo.
  echo BLAD: czesc polskich tekstow nie miesci sie w limitach ^(raport powyzej^).
  echo Nic nie zostalo zapisane do kopii poza ewentualnym krokiem apply.
  echo Skroc odrzucone kwestie po PL: i uruchom ponownie.
  pause
  exit /b 1
)

echo.
echo Gotowe: %OUT%
echo UWAGA: kroki powyzsze wgrywaja same dialogi do STAGE.BIN.
echo Polska czcionka w ELF gry to osobny krok testowy PATCH_TEST.bat
echo - do czasu potwierdzenia jej w PCSX2 polskie znaki moga sie
echo wyswietlac nieprawidlowo. Zrob screeny pierwszej sceny dialogowej.
echo.
pause
