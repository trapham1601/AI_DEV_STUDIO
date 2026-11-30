@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -m pip install psutil "Pillow>=11,<14" "pypdf>=5,<7" "pywebview>=6.2,<7" "pythonnet>=3.2,<4"
) else (
  python -m pip install psutil "Pillow>=11,<14" "pypdf>=5,<7" "pywebview>=6.2,<7" "pythonnet>=3.2,<4"
)
pause
