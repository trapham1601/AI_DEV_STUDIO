@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
chcp 65001 >nul
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -X utf8 -m unittest discover -s tests -v
) else (
  python -X utf8 -m unittest discover -s tests -v
)
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
