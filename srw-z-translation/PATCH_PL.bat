@echo off
rem ============================================================================
rem  SRW Z Polish Translation - One-Click Patcher
rem  Double-click to patch your game (or drop the ISO on this file).
rem
rem  Output:  output\SRW_Z_PL_v*.iso          (load in PCSX2)
rem           output\SRW_Z_PL_v*_raport.json
rem
rem  Your original ISO is only read. Nothing in output\ is ever overwritten.
rem  Needs Python 3.8+ only: no extra packages, no network.
rem ============================================================================
setlocal
cd /d "%~dp0"
if not defined SRW_KEEP_WINDOW set "SRW_KEEP_WINDOW=1" & cmd /k ""%~f0" %*" & exit /b
echo [PATCH] folder: %~dp0
ver
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

echo.
echo  ============================================
echo   Super Robot Wars Z - Polish Translation
echo   One-Click Patcher
echo  ============================================
echo.

rem ===== Python =====
set "PY="
py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys" >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo  [!] Python not found. Trying winget...
  where winget >nul 2>&1
  if not errorlevel 1 (
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    if not errorlevel 1 set "PY=py -3"
  )
)
if not defined PY (
  echo  [X] No Python. Install from https://www.python.org/downloads/
  echo      and check "Add python.exe to PATH".
  goto :finish
)
%PY% -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>&1
if errorlevel 1 (
  echo  [X] Python 3.8 or newer is required.
  goto :finish
)
echo  [OK] Python found.

rem ===== ISO picker =====
set "ISOFILE=%~1"
if defined ISOFILE goto :have_iso
echo.
echo  Select your original game ISO (SLPS-25887)...
%PY% "tools\pick_path.py" iso --out "chosen_iso.txt" --title "Wybierz oryginalne ISO Super Robot Wars Z (SLPS-25887)"
if not exist "chosen_iso.txt" (
  echo  [X] No ISO selected.
  goto :finish
)
set /p "ISOFILE=" < "chosen_iso.txt"
del "chosen_iso.txt" >nul 2>&1
if not defined ISOFILE (
  echo  [X] No ISO selected.
  goto :finish
)
:have_iso
echo  [OK] ISO: "%ISOFILE%"

rem ===== Build =====
echo.
echo  ============================================
echo   Building Polish ISO (1-5 minutes)...
echo  ============================================
echo.
%PY% "tools\srwz_build.py" --iso "%ISOFILE%" --folder "output"
if errorlevel 1 (
  echo.
  echo  [X] Build FAILED. The original ISO is untouched.
  goto :finish
)

echo.
echo  ============================================
echo   BUILD COMPLETE!
echo  ============================================
echo   Load the new ISO from output\ in PCSX2 (full boot, not an old save state).
echo   See CZYTAJ_TO.txt for details.

:finish
echo.
echo  Press any key to close.
pause >nul
