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
  echo Nie znaleziono Pythona. Zainstaluj Python 3.10+ z https://www.python.org/downloads/
  echo ^(zaznacz "Add python.exe to PATH"^), potem uruchom ten plik jeszcze raz.
  pause
  exit /b 1
)

echo Wskaż oryginalne ISO SRW Z ^(SLPS-25887^):
set ISO=
set /p ISO=  ^>
if not defined ISO (
  echo Brak ISO.
  pause
  exit /b 1
)

echo.
echo 1. Przetwarzanie plików MD na JSON...
%PY% "%~dp0..\tools\apply_pl_translation.py" --iso "%ISO%" --json-out "%~dp0translation.json" --no-apply

if errorlevel 1 (
  echo.
  echo BLAD: przetwarzanie zmarło.
  pause
  exit /b 1
)

echo.
echo 2. Sprawdzanie i wstrzykiwanie do ISO...
%PY% "%~dp0..\vendor\retro-trans\tools\apply_script.py" "%ISO%" "%~dp0translation.json" --write

if errorlevel 1 (
  echo.
  echo BLAD: apply_script.py zmarł. Zobacz komunikaty powyżej.
  pause
  exit /b 1
)

echo.
echo 3. Weryfikacja wskaźników...
%PY% "%~dp0..\vendor\retro-trans\tools\verify_pointers.py" "%ISO%" --min 85

if errorlevel 1 (
  echo.
  echo UWAGA: verify_pointers.py wykrył problemy. Zobacz komunikaty powyżej.
  echo ISO może być uszkodzone - zalecane jest przetestowanie w PCSX2.
) else (
  echo.
  echo OK: weryfikacja przeszła.
)

echo.
echo ==============================================
echo  Gotowe. Uruchom nową grę z patchowanego ISO w PCSX2.
echo  Pamietaj o zrobieniu backupu ISO przed patchowaniem.
echo ==============================================
echo.
pause
