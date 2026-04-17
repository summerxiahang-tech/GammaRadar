@echo off
REM ============================================
REM Backup launcher - Browser mode
REM Use this if the desktop window (GammaRadar.vbs) has issues.
REM Opens http://localhost:8501 in your browser.
REM ============================================
cd /d "%~dp0"

if not exist ".installed" (
    echo Please run Setup.bat first to install dependencies.
    pause
    exit /b 1
)

echo Browser will open http://localhost:8501 automatically.
echo Close this window to exit.
".venv\Scripts\python.exe" -m streamlit run app.py
pause
