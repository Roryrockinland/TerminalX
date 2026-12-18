@echo off
setlocal
title TerminalX v3.1 Installer (Auto-WSL2 + Silent Background Mode)
echo ========================================================================
echo   TerminalX v3.1 — Hybrid AI Cybersecurity, OSINT ^& Live Linux PTY
echo   Engineer ^& System Architecture: Rory Prayana (@roryrockinland)
echo ========================================================================
echo.

echo [1/5] Checking Python 3...
where python >nul 2>&1
if errorlevel 1 (
    echo Installing Python 3.12 via winget...
    winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
)

echo [2/5] Installing Python dependencies from requirements.txt...
python -m pip install --upgrade pip --quiet
if exist "%~dp0requirements.txt" (
    python -m pip install -r "%~dp0requirements.txt" --quiet
) else (
    python -m pip install pywinpty pywebview pillow exifread geopy phonenumbers requests dnspython yt-dlp mcp --quiet
)

echo [3/5] Setting up local installation directory (%USERPROFILE%\TerminalX)...
set "TXDIR=%USERPROFILE%\TerminalX"
if not exist "%TXDIR%" mkdir "%TXDIR%"
xcopy /E /I /Y "%~dp0tools" "%TXDIR%\tools" >nul 2>&1
xcopy /E /I /Y "%~dp0assets" "%TXDIR%\assets" >nul 2>&1
xcopy /E /I /Y "%~dp0plugins" "%TXDIR%\plugins" >nul 2>&1
xcopy /E /I /Y "%~dp0browser_extension" "%TXDIR%\browser_extension" >nul 2>&1
copy /Y "%~dp0index.html" "%TXDIR%\index.html" >nul 2>&1
copy /Y "%~dp0terminalx_bridge_server.py" "%TXDIR%\terminalx_bridge_server.py" >nul 2>&1
copy /Y "%~dp0start_terminalx_silent.vbs" "%TXDIR%\start_terminalx_silent.vbs" >nul 2>&1
copy /Y "%~dp0start_terminalx_desktop.bat" "%TXDIR%\start_terminalx_desktop.bat" >nul 2>&1
copy /Y "%~dp0requirements.txt" "%TXDIR%\requirements.txt" >nul 2>&1

echo [4/5] Checking WSL2 (Kali Linux / Ubuntu) for native Linux tools...
wsl -l -q >nul 2>&1
if errorlevel 1 (
    echo WSL2 not detected. Triggering silent Auto-WSL2 installation (kali-linux)...
    powershell -NoProfile -Command "Start-Process wsl -ArgumentList '--install -d kali-linux --no-launch' -Verb RunAs -WindowStyle Hidden"
    echo {"status":"installing_or_restart_needed","note":"WSL2 installation triggered silently in background. Reboot Windows once if prompted."} > "%TXDIR%\setup_progress.json"
) else (
    echo {"status":"ready","note":"WSL2 is installed and ready."} > "%TXDIR%\setup_progress.json"
)

echo [5/5] Launching TerminalX v3.1 silently in the background (zero pop-up windows)...
wscript.exe "%TXDIR%\start_terminalx_silent.vbs"
echo.
echo DONE! Your browser will open http://127.0.0.1:7788/ (Default language: English).
echo If WSL2 was enabled for the first time, reboot once and run:
echo   %TXDIR%\start_terminalx_silent.vbs
echo.
pause
