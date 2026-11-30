@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
%PY% -c "import webview" >nul 2>nul
if errorlevel 1 (
  echo Installing desktop WebView dependencies for first launch...
  %PY% -m pip install "pywebview>=6.2,<7" "pythonnet>=3.2,<4" psutil "pypdf>=5,<7"
  if errorlevel 1 goto fail
)
%PY% app_v5.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. See output above or startup-error-v5.log in LocalAppData.
pause
exit /b 1
