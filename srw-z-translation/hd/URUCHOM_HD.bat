@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "PYTHONUTF8=1"
title SRW Z HD v1.3
set "TU=%~dp0"
set "BAZA=%LOCALAPPDATA%\SRWZ_HD"
set "ISO=%~1"
if "%SRWZ_TRYB%"=="zrzuty" goto folder
if not defined ISO if exist "%TU%..\PS2 SRWZ.iso" set "ISO=%TU%..\PS2 SRWZ.iso"
if not defined ISO set /p "ISO=Przeciagnij tutaj plik ISO gry i nacisnij Enter: "
set "ISO=%ISO:"=%"
if not exist "%ISO%" echo Nie znaleziono pliku ISO.& goto koniec
:folder
echo.
echo Podaj folder replacements z PCSX2 (konczy sie na textures\SLPS-25887\replacements).
echo Sam Enter = zapis do %BAZA%\replacements
set "WYNIK="
set /p "WYNIK=Folder: "
if not defined WYNIK set "WYNIK=%BAZA%\replacements"
set "GLOWNY=%WYNIK:"=%"
if "%GLOWNY:~-1%"=="\" set "GLOWNY=%GLOWNY:~0,-1%"
set "WYNIK=%GLOWNY%\srwz_hd_v1.3"
set "PY="
py -3 -c "import sys;sys.exit(sys.version_info<(3,10) or sys.maxsize<2**32)" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys;sys.exit(sys.version_info<(3,10) or sys.maxsize<2**32)" >nul 2>&1 && set "PY=python"
if not defined PY echo Potrzebny jest 64-bitowy Python 3.10 lub nowszy: https://www.python.org/downloads/& goto koniec
set "V=%BAZA%\venv\Scripts\python.exe"
if not exist "%V%" echo Przygotowuje srodowisko Python...& %PY% -m venv "%BAZA%\venv"
if not exist "%V%" echo Nie udalo sie utworzyc srodowiska Python.& goto koniec
"%V%" -c "import numpy,PIL,xxhash,onnxruntime" >nul 2>&1 && goto licz
echo Pobieram biblioteki...
"%V%" -m pip install --disable-pip-version-check -q numpy pillow xxhash || (echo Blad pobierania bibliotek.& goto koniec)
"%V%" -m pip install --disable-pip-version-check -q onnxruntime-directml || "%V%" -m pip install --disable-pip-version-check -q onnxruntime || (echo Blad pobierania ONNX Runtime.& goto koniec)
:licz
"%V%" -c "import ncnn" >nul 2>&1 || "%V%" -m pip install --disable-pip-version-check -q ncnn || echo Brak biblioteki Vulkan, program sprobuje inaczej.
if "%SRWZ_TRYB%"=="zrzuty" goto zrzuty
"%V%" "%TU%dane\srwz_hd.py" --iso "%ISO%" --wynik "%WYNIK%" --pomin "%GLOWNY%" %SRWZ_OPCJE%
goto wynik
:zrzuty
"%V%" "%TU%dane\srwz_hd.py" --zrzuty "%GLOWNY%\..\dumps" --wynik "%WYNIK%" --pomin "%GLOWNY%" %SRWZ_OPCJE%
:wynik
echo.
echo Wynik: %WYNIK%
:koniec
pause
