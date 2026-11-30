@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
where py >nul 2>nul
if errorlevel 1 (python -X utf8 benchmark_agent.py %*) else (py -3 -X utf8 benchmark_agent.py %*)
set CODE=%ERRORLEVEL%
echo Exit code: %CODE%
pause
exit /b %CODE%
