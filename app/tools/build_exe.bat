@echo off
setlocal
chcp 65001 >nul
title DeskTab - EXE Builder
cd /d "%~dp0.."

set "RUN_PY=python"
if exist ".venv\Scripts\python.exe" set "RUN_PY=.venv\Scripts\python.exe"

echo [*] Paketler kontrol ediliyor / Checking packages...
"%RUN_PY%" -m pip install --quiet --disable-pip-version-check -r tools\requirements.txt pyinstaller
if errorlevel 1 goto :failed

rem A rebuild wipes the output folder; keep the user's PIN and settings.
if exist "dist\DeskTab\config.json" copy /y "dist\DeskTab\config.json" "dist\config.keep" >nul

echo [*] DeskTab.exe derleniyor / Building...
"%RUN_PY%" -m PyInstaller --noconfirm --clean --log-level WARN --onedir --windowed ^
  --name DeskTab --specpath build ^
  --add-data "%CD%\web;web" --add-data "%CD%\icon.ico;." ^
  --icon "%CD%\icon.ico" ^
  --collect-submodules dxcam --collect-submodules comtypes ^
  --exclude-module PIL ^
  server.py
if errorlevel 1 goto :failed

if exist "dist\config.keep" move /y "dist\config.keep" "dist\DeskTab\config.json" >nul

rem Ship cloudflared with the app. If this download fails, DeskTab fetches it on first start.
if not exist "bin\cloudflared.exe" (
    mkdir bin 2>nul
    curl.exe --fail --location --silent --show-error --output "bin\cloudflared.download" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" && move /y "bin\cloudflared.download" "bin\cloudflared.exe" >nul
)
if exist "bin\cloudflared.exe" (
    mkdir "dist\DeskTab\bin" 2>nul
    copy /y "bin\cloudflared.exe" "dist\DeskTab\bin\" >nul
)
echo [+] Hazir / Ready: %CD%\dist\DeskTab\DeskTab.exe
if not "%1"=="--no-pause" pause
exit /b 0

:failed
echo [-] Derleme basarisiz / Build failed.
if not "%1"=="--no-pause" pause
exit /b 1
