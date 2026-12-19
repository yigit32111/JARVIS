@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "frontend\dist\index.html" goto setup
:run
".venv\Scripts\python.exe" -m jarvis --open
if errorlevel 1 pause
exit /b
:setup
powershell.exe -NoProfile -File "%~dp0Kurulum.ps1"
if not errorlevel 1 goto run
pause
exit /b 1
