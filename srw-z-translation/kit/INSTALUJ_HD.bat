@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "RESULT=1"
set "DRY=0"
set "FACTOR=4"
set "LOG="

rem Usage: INSTALUJ_HD.bat [--dry-run] [--factor N] [ISO] [output-directory]
if /i "%~1"=="--dry-run" (
  set "DRY=1"
  shift
)
if /i "%~1"=="--factor" (
  if "%~2"=="" goto usage
  set "FACTOR=%~2"
  shift
  shift
)
if not "%~3"=="" goto usage
set "ISO=%~1"
set "OUT=%~2"

if not defined ISO (
  echo Otwieranie okna wyboru ISO...
  set "PS=powershell"
  where powershell >nul 2>&1
  if errorlevel 1 set "PS=pwsh"
  if not exist "%~dp0choose_iso.ps1" (
    echo Brakuje choose_iso.ps1. Rozpakuj caly zestaw.
    set "RESULT=2"
    goto finish
  )
  for /f "usebackq delims=" %%I in (`!PS! -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0choose_iso.ps1"`) do set "ISO=%%I"
)
if not defined ISO (
  echo Nie wybrano ISO.
  echo Wybierz plik w oknie dialogowym albo podaj sciezke jako pierwszy argument.
  set "RESULT=2"
  goto finish
)
set "ISO=%ISO:"=%"
if not defined ISO goto usage
if not exist "%ISO%" (
  echo Nie znaleziono ISO: %ISO%
  goto finish
)
if not defined OUT set "OUT=%~dp0hd-output"
set "OUT=%OUT:"=%"
if not exist "%OUT%" md "%OUT%"
if not exist "%OUT%\" (
  echo Nie udalo sie utworzyc katalogu: %OUT%
  goto finish
)
set "LOG=%OUT%\installer.log"

rem Only supported 64-bit CPython versions have the bundled offline wheels.
set "PY="
py -3 -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] <= (3,14) and sys.maxsize > 2**32 else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] <= (3,14) and sys.maxsize > 2**32 else 1)" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Potrzebny jest 64-bitowy CPython 3.10-3.14 z venv i pip.
  echo Zaznacz Add python.exe to PATH albo uruchom instalator z wlasciwym py -3.
  goto finish
)
if not exist "%~dp0wheels\*.whl" (
  echo Brakuje katalogu wheels z offline zaleznosciami. Rozpakuj caly zestaw.
  goto finish
)

set "VENV=%~dp0.venv-hd"
if not exist "%VENV%\Scripts\python.exe" (
  echo Tworzenie lokalnego srodowiska Python...
  %PY% -m venv "%VENV%"
  if errorlevel 1 goto finish
)
set "PYHD=%VENV%\Scripts\python.exe"
if not exist "%PYHD%" (
  echo Nie udalo sie utworzyc srodowiska: %VENV%
  goto finish
)
"%PYHD%" -c "import numpy, PIL, xxhash" >nul 2>&1
if errorlevel 1 (
  echo Instalowanie zaleznosci w trybie offline...
  "%PYHD%" -m pip install --disable-pip-version-check --no-index --find-links "%~dp0wheels" -r "%~dp0requirements.txt"
  if errorlevel 1 (
    echo Brak zgodnego wheel dla tego Pythona/architektury albo uszkodzony wheel.
    echo Zobacz WHEELS.md; nie jest wykonywane pobieranie z internetu.
    goto finish
  )
)

>>"%LOG%" echo SRW Z HD installer - %DATE% %TIME%
>>"%LOG%" echo ISO: %ISO%
>>"%LOG%" echo Output: %OUT%
>>"%LOG%" echo Factor: %FACTOR% Dry-run: %DRY%

rem Hash the source without changing it; the helper streams large images.
"%PYHD%" "%~dp0tools\hash_file.py" "%ISO%" "%OUT%\iso-sha256.txt" >>"%LOG%" 2>&1
if errorlevel 1 (
  set "RESULT=!ERRORLEVEL!"
  goto run_done
)

set "ALPHA="
if defined SRWZ_HD_TA0 set "ALPHA=%ALPHA% --alpha-ta0 %SRWZ_HD_TA0%"
if defined SRWZ_HD_TA1 set "ALPHA=%ALPHA% --alpha-ta1 %SRWZ_HD_TA1%"
if defined SRWZ_HD_AEM set "ALPHA=%ALPHA% --alpha-aem %SRWZ_HD_AEM%"
rem Optional category/palette/canvas settings are read from the environment by srwz_batch.py.
rem SRWZ_HD_CATEGORY_MAP, SRWZ_HD_PALETTE_ASSOCIATIONS, SRWZ_HD_CONTACT_SHEET_CATEGORY,
rem SRWZ_HD_TARGET_4K, SRWZ_HD_TARGET_WIDTH and SRWZ_HD_TARGET_HEIGHT are fallbacks.
>>"%LOG%" echo Pipeline: %PYHD% tools\srwz_batch.py --iso "%ISO%" --output-dir "%OUT%" --factor %FACTOR% %ALPHA%
if "%DRY%"=="1" goto dry_pipeline
"%PYHD%" "%~dp0tools\srwz_batch.py" --iso "%ISO%" --output-dir "%OUT%" --factor %FACTOR% %ALPHA% >>"%LOG%" 2>&1
set "RESULT=%ERRORLEVEL%"
goto run_done
:dry_pipeline
"%PYHD%" "%~dp0tools\srwz_batch.py" --iso "%ISO%" --output-dir "%OUT%" --factor %FACTOR% %ALPHA% --dry-run >>"%LOG%" 2>&1
set "RESULT=%ERRORLEVEL%"

:run_done
if "%RESULT%"=="0" (
  echo.
  echo Gotowe. Wynik: %OUT%
  echo Raport: %OUT%\report.json
  if "%DRY%"=="1" echo Dry-run: nie zapisano obrazow.
  echo Przejrzyj report.json przed skopiowaniem replacements do PCSX2.
) else (
  echo.
  echo Pipeline zakonczyl sie bledem (%RESULT%). Szczegoly: %LOG%
)
goto finish

:usage
echo Usage: INSTALUJ_HD.bat [--dry-run] [--factor N] [ISO] [output-directory]
set "RESULT=2"

:finish
if defined LOG if not "%RESULT%"=="0" echo Blad. Szczegoly: %LOG%
if not defined LOG echo Blad. Uruchomienie przerwane przed utworzeniem logu.
pause
endlocal & exit /b %RESULT%
