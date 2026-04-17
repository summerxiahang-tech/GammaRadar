@echo off
cd /d "%~dp0"

REM Clean up stale files from any previous failed run
if exist ".installed" del /f /q ".installed"
if exist ".installed.delete_me" del /f /q ".installed.delete_me"

echo ========================================
echo   Gamma Squeeze Radar - First-Time Setup
echo ========================================
echo.
echo This will create a local virtual environment (.venv)
echo inside this folder. Nothing is installed system-wide.
echo.

REM ============================================
REM Find the best Python (3.12 > 3.11 > 3.10 > 3.9)
REM Uses Windows Python Launcher "py" which sees ALL installed versions
REM regardless of PATH order.
REM ============================================
set PY_CMD=
echo Searching for compatible Python...

py -3.12 --version >nul 2>&1
if not errorlevel 1 (
    set PY_CMD=py -3.12
    echo   Found: Python 3.12 via py launcher
    goto :found_python
)

py -3.11 --version >nul 2>&1
if not errorlevel 1 (
    set PY_CMD=py -3.11
    echo   Found: Python 3.11 via py launcher
    goto :found_python
)

py -3.10 --version >nul 2>&1
if not errorlevel 1 (
    set PY_CMD=py -3.10
    echo   Found: Python 3.10 via py launcher
    goto :found_python
)

REM Fallback: try the default "python" on PATH
python --version >nul 2>&1
if not errorlevel 1 (
    for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set PYVER=%%v
    echo %PYVER% | findstr /b "3.9.7" >nul
    if not errorlevel 1 (
        echo.
        echo ========================================
        echo [CRITICAL] Only Python 3.9.7 found!
        echo ========================================
        echo.
        echo Python 3.9.7 has a known bug - streamlit refuses to install.
        echo.
        echo You need to install Python 3.10, 3.11, or 3.12.
        echo.
        echo Download Python 3.12.7:
        echo https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe
        echo.
        echo During install, CHECK "Add python.exe to PATH".
        echo The "py launcher" will also be installed by default.
        echo.
        echo After install, close ALL cmd windows, then run Clean.bat and Setup.bat.
        echo.
        pause
        exit /b 1
    )
    set PY_CMD=python
    echo   Using default python from PATH (version: %PYVER%^)
    goto :found_python
)

echo.
echo [ERROR] No Python found at all.
echo Please install Python 3.12 from:
echo   https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe
echo During install, CHECK "Add python.exe to PATH".
pause
exit /b 1

:found_python
echo Using: %PY_CMD%
%PY_CMD% --version
echo.

echo [Step 1/4] Creating virtual environment (.venv)...
if exist ".venv" (
    echo .venv already exists, removing old one...
    rmdir /s /q ".venv"
)
%PY_CMD% -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create venv.
    echo Your Python may be missing the 'venv' module.
    pause
    exit /b 1
)

echo.
echo [Step 2/4] Upgrading pip inside venv...
".venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo [ERROR] Failed to upgrade pip.
    pause
    exit /b 1
)

echo.
echo [Step 3/4] Installing dependencies (takes 2-4 minutes)...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Dependency install failed.
    echo.
    echo Possible causes:
    echo  - Network issue (try again or switch network)
    echo  - Python version too old (install Python 3.12)
    echo.
    pause
    exit /b 1
)

echo.
echo [Step 4/4] Verifying install...
".venv\Scripts\python.exe" -c "import streamlit, yfinance, plotly, webview; print('All modules OK')"
if errorlevel 1 (
    echo [WARNING] Some modules failed to import. The app may still work.
)

echo installed > .installed

echo.
echo ========================================
echo   [OK] Setup complete!
echo.
echo   From now on, double-click GammaRadar.vbs
echo   (no black console window)
echo.
echo   Backup launcher: GammaRadar.bat
echo ========================================
echo.
pause
