@echo off
setlocal
cd /d "%~dp0"
py -3.12 -c "import sys" >nul 2>nul
if not errorlevel 1 goto ready
winget install --id Python.Python.3.12 -e --scope user --source winget
if errorlevel 1 goto fail
:ready
echo Python 3.12 ready. Restart Studio. Media libraries and model weights are installed on first use.
pause
exit /b 0
:fail
echo Install Python 3.12 from https://www.python.org/downloads/ and retry.
pause
exit /b 1
