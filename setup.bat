@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title DeskTab - Installer / Kurulum Sihirbazi

set "ROOT_DIR=%~dp0"
set "APP_DIR=%ROOT_DIR%app\"
cd /d "%ROOT_DIR%"

if not exist "%APP_DIR%server.py" (
    echo [-] HATA: app\server.py bulunamadi. Proje dosyalarini eksiksiz cikartin.
    pause
    exit /b 1
)

color 0B
cls
echo =================================================================
echo       DeskTab - Turn Your PC Screen into a Tablet
echo       DeskTab - Bilgisayarinizi Telefondan Tablete Donusturun
echo                       Created by jeaxwd
echo =================================================================
echo.
echo Lutfen bir dil secin / Please select your language:
echo   [1] Turkce
echo   [2] English
echo.
set /p LANG_CHOICE="Seciminiz / Your Choice: "

set "LANG=tr"
if "%LANG_CHOICE%"=="2" set "LANG=en"

cls
echo =================================================================
if "%LANG%"=="tr" echo                DeskTab - Kurulum Baslatildi
if "%LANG%"=="en" echo                DeskTab - Installation Started
echo =================================================================
echo.

if "%LANG%"=="tr" echo [ADIM 1/5] Python Calisma Ortami Kontrol Ediliyor...
if "%LANG%"=="en" echo [STEP 1/5] Checking Python Runtime Environment...
echo ----------------------------------------------------

:: 1. Python Check & Auto-Install (run it: "python" may only be the Microsoft Store stub)
set "PYTHON_CMD="
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYTHON_CMD=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PYTHON_CMD (
    python -c "import sys; raise SystemExit(sys.version_info < (3, 10))" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)
if not defined PYTHON_CMD (
    py -3 -c "import sys; raise SystemExit(sys.version_info < (3, 10))" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
    if "%LANG%"=="tr" echo [!] Python bulunamadi. Otomatik kurulum deneniyor...
    if "%LANG%"=="en" echo [!] Python not found. Attempting automatic installation...
    
    where winget >nul 2>&1
    if not errorlevel 1 (
        winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
    ) else (
        echo [-] winget bulunamadi. Python'i python.org adresinden kurup kurulumu yeniden calistirin.
    )
    
    set "PATH=%LocalAppData%\Programs\Python\Python312;%LocalAppData%\Programs\Python\Python312\Scripts;%PATH%"
    set "PYTHON_CMD=%LocalAppData%\Programs\Python\Python312\python.exe"
    if exist "!PYTHON_CMD!" goto :python_ready
    set "PYTHON_CMD="
    python -c "import sys; raise SystemExit(sys.version_info < (3, 10))" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
    if not defined PYTHON_CMD (
        py -3 -c "import sys; raise SystemExit(sys.version_info < (3, 10))" >nul 2>&1
        if not errorlevel 1 set "PYTHON_CMD=py -3"
    )
    if not defined PYTHON_CMD (
        echo [-] Python kurulumu dogrulanamadi. Python 3.12'i python.org adresinden kurup tekrar deneyin.
        pause
        exit /b 1
    )
)

:python_ready
%PYTHON_CMD% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
    echo [-] Python 3.10 veya daha yeni bir surum gerekli.
    pause
    exit /b 1
)

echo [+] Python OK:
%PYTHON_CMD% --version
echo.

:: 2. Setup Virtual Environment
if "%LANG%"=="tr" echo [ADIM 2/5] Izole Calisma Alani Hazirlaniyor...
if "%LANG%"=="en" echo [STEP 2/5] Setting up isolated environment...
echo ----------------------------------------------------

set "VENV_PY=%APP_DIR%.venv\Scripts\python.exe"

:: Check if an existing venv belongs to another PC/user or has broken python path
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import sys" >nul 2>&1
    if errorlevel 1 (
        if "%LANG%"=="tr" echo [*] Eski veya baska bilgisayara ait sanal ortam tespit edildi, temizlenip yeniden kuruluyor...
        if "%LANG%"=="en" echo [*] Outdated or foreign virtual environment detected, recreating for this PC...
        rmdir /s /q "%APP_DIR%.venv" >nul 2>&1
    )
)

if not exist "%VENV_PY%" (
    %PYTHON_CMD% -m venv "%APP_DIR%.venv"
    if errorlevel 1 (
        echo [-] HATA: Python sanal ortami olusturulamadi.
        echo [-] ERROR: Could not create the Python virtual environment.
        pause
        exit /b 1
    )
)
if not exist "%VENV_PY%" (
    echo [-] HATA: Sanal ortam Python dosyasi bulunamadi: %VENV_PY%
    pause
    exit /b 1
)
echo [+] Python Runner: %VENV_PY%
echo.

:: 3. Install Requirements
if "%LANG%"=="tr" (
    echo [ADIM 3/5] Gerekli Kutuphaneler Yukleniyor...
    echo [*] Lutfen bekleyin: aiohttp, mss, Pillow, qrcode, numpy, opencv...
) else (
    echo [STEP 3/5] Installing Required Libraries...
    echo [*] Please wait: aiohttp, mss, Pillow, qrcode, numpy, opencv...
)
echo ----------------------------------------------------

"%VENV_PY%" -m ensurepip --upgrade
if errorlevel 1 (
    echo [-] HATA: pip hazirlanamadi. Python kurulumunuzu onarin.
    pause
    exit /b 1
)
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 (
    echo [-] HATA: pip guncellenemedi. Internet/baglantiyi kontrol edip tekrar deneyin.
    pause
    exit /b 1
)
"%VENV_PY%" -m pip install --disable-pip-version-check -r "%APP_DIR%tools\requirements.txt"
if errorlevel 1 (
    echo [-] HATA: Kutuphaneler yuklenemedi. Internet, disk alani ve guvenlik duvarini kontrol edin.
    echo [-] ERROR: Dependency installation failed. Check internet, disk space and firewall.
    pause
    exit /b 1
)
echo [+] Libraries installed and verified.
echo.

:: 4. Cloudflared Engine Check
if "%LANG%"=="tr" echo [ADIM 4/5] Cloudflare Guvenli Tunel Motoru Kontrol Ediliyor...
if "%LANG%"=="en" echo [STEP 4/5] Checking Cloudflare Secure Tunnel Engine...
echo ----------------------------------------------------

set "HAS_CF=0"
where cloudflared >nul 2>&1
if not errorlevel 1 set "HAS_CF=1"
if exist "%APP_DIR%bin\cloudflared.exe" set "HAS_CF=1"

if "!HAS_CF!"=="0" (
    if "%LANG%"=="tr" echo [*] cloudflared indiriliyor. Indirme olmazsa yerel ag baglantisi yine kullanilabilir.
    if "%LANG%"=="en" echo [*] Downloading cloudflared. Local-network access still works if download fails.
    if not exist "%APP_DIR%bin" mkdir "%APP_DIR%bin"
    if exist "%APP_DIR%bin\cloudflared.download" del /q "%APP_DIR%bin\cloudflared.download"
    where curl.exe >nul 2>&1
    if not errorlevel 1 curl.exe --fail --location --silent --show-error --output "%APP_DIR%bin\cloudflared.download" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
    if exist "%APP_DIR%bin\cloudflared.download" move /y "%APP_DIR%bin\cloudflared.download" "%APP_DIR%bin\cloudflared.exe" >nul
    if exist "%APP_DIR%bin\cloudflared.exe" (
        echo [+] cloudflared.exe downloaded.
    ) else (
        echo [!] cloudflared indirilemedi. Kurulum devam edecek; Cloudflare icin internet/firewall gerekebilir.
    )
)
echo.

:: 5. System Self-Check
if "%LANG%"=="tr" echo [ADIM 5/5] Tum Sistem Bilesenleri Dogrulaniyor...
if "%LANG%"=="en" echo [STEP 5/5] Verifying All System Components...
echo ----------------------------------------------------
"%VENV_PY%" "%APP_DIR%tools\setup_check.py" %LANG%
if errorlevel 1 (
    echo [-] HATA: Sistem kontrolu basarisiz. Yukaridaki eksikleri giderip tekrar kurun.
    pause
    exit /b 1
)
echo.

:: 6. Create Desktop Shortcut WITH CUSTOM ICON
if "%LANG%"=="tr" echo [*] Masaustunuze Ozel Logolu 'DeskTab' Kisayolu Ekleniyor...
if "%LANG%"=="en" echo [*] Creating Desktop Shortcut 'DeskTab' with Custom Icon...

set "TARGET_BAT=%APP_DIR%start.bat"
set "ICON_FILE=%APP_DIR%icon.ico"
set "SHORTCUT_SCRIPT=%APP_DIR%tools\create_shortcut.ps1"

if not exist "%TARGET_BAT%" set "TARGET_BAT=%~dp0app\start.bat"
if not exist "%ICON_FILE%" set "ICON_FILE=%~dp0app\icon.ico"
if not exist "%SHORTCUT_SCRIPT%" set "SHORTCUT_SCRIPT=%~dp0app\tools\create_shortcut.ps1"

set "SHORTCUT_WORKING_DIR=%ROOT_DIR%app"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SHORTCUT_SCRIPT%" -TargetBat "%TARGET_BAT%" -WorkingDir "%SHORTCUT_WORKING_DIR%" -IconPath "%ICON_FILE%"
if errorlevel 1 (
    echo [-] Kisayol olusturulamadi. Masaustune app\start.bat kisayolu ekleyebilirsiniz.
) else (
    echo [+] DeskTab masaustu kisayolu dogrulandi.
)
echo.
echo =================================================================
if "%LANG%"=="tr" (
    echo  [✓] TEBRIKLER Kurulum Basariyla Tamamlandi!
    echo  [✓] Masaustunuzde tablet simgeli 'DeskTab' kisayolu hazir.
    echo  [✓] Bundan sonra her zaman masaustundeki kisayoldan acabilirsiniz.
    echo =================================================================
    echo.
    echo DeskTab simdi baslatilsin mi?
    set "RUN_NOW=E"
    set /p RUN_NOW="Seciminiz [E/H] (Varsayilan: E): "
    if /i "!RUN_NOW!"=="h" (
        echo [*] Istediginiz zaman masaustundeki DeskTab kisayoluna tiklayabilirsiniz.
        pause
        exit /b 0
    )
) else (
    echo  [✓] CONGRATULATIONS Setup Completed Successfully!
    echo  [✓] 'DeskTab' shortcut with custom icon is now on your Desktop.
    echo  [✓] From now on, you can always launch it directly from Desktop.
    echo =================================================================
    echo.
    echo Launch DeskTab now?
    set "RUN_NOW=Y"
    set /p RUN_NOW="Your choice [Y/N] (Default: Y): "
    if /i "!RUN_NOW!"=="n" (
        echo [*] You can launch anytime from the Desktop shortcut.
        pause
        exit /b 0
    )
)

echo.
cd /d "%APP_DIR%"
start "" "%APP_DIR%.venv\Scripts\pythonw.exe" "%APP_DIR%server.py"
