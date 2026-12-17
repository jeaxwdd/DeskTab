@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title DeskTab - Tek Tıkla Başlat / One-Click Launcher

set "PROJECT_DIR=%~dp0"
cd /d "%PROJECT_DIR%"

set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

echo =================================================================
echo        DeskTab - PC Tablet Uzaktan Kontrol Sistemi
echo        DeskTab - PC Tablet Remote Control System
echo =================================================================
echo.

:: Use the app-local virtual environment; verify it works on this PC
set "RUN_PY=%PROJECT_DIR%.venv\Scripts\python.exe"
if not exist "%RUN_PY%" (
    echo [*] Ilk kurulum gereklidir, otomatik kurulum baslatiliyor...
    call "%PROJECT_DIR%..\setup.bat"
    exit /b %errorlevel%
)

:: Test if virtualenv Python executable can run on this specific machine
"%RUN_PY%" -c "import sys" >nul 2>&1
if errorlevel 1 (
    echo [*] Sanal ortam bu bilgisayara uyumlu degil, setup.bat ile onariliyor...
    call "%PROJECT_DIR%..\setup.bat"
    exit /b %errorlevel%
)

"%RUN_PY%" -c "import aiohttp, mss, PIL, qrcode, numpy, cv2; from importlib.metadata import version; version('dxcam')" >nul 2>&1
if errorlevel 1 (
    echo [*] Eksik bilesenler tespit edildi, otomatik kurulum baslatiliyor...
    call "%PROJECT_DIR%..\setup.bat"
    exit /b %errorlevel%
)

:: Start from app directory, while the server resolves resources relative to itself.
echo [*] Sunucu ve Cloudflare baslatiliyor... / Starting server...
echo.
"%RUN_PY%" "%PROJECT_DIR%server.py"

if %errorlevel% neq 0 (
    echo.
    echo [!] Sunucu beklenmeyen bir sekilde kapandi.
    echo [!] Server exited with an error. Lutfen setup.bat calistirip tekrar deneyin.
    pause
)
