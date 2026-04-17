@echo off
REM Clean up everything so Setup.bat can start fresh.
REM Safe to run anytime.
cd /d "%~dp0"

echo Cleaning up .venv and marker files...
if exist ".installed" del /f /q ".installed"
if exist ".installed.delete_me" del /f /q ".installed.delete_me"
if exist ".venv" rmdir /s /q ".venv"

echo.
echo Done. Now double-click Setup.bat to reinstall.
pause
