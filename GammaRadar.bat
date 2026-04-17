@echo off
cd /d "%~dp0"

if not exist ".installed" (
    echo Please run Setup.bat first to install dependencies.
    pause
    exit /b 1
)

REM Launch silently using venv's pythonw (this window closes immediately)
start "" ".venv\Scripts\pythonw.exe" desktop_app.py
exit
