@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "BUILDENV=%CD%\.build-venv"
if not exist "%BUILDENV%\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv "%BUILDENV%"
    ) else (
        py -3 -m venv "%BUILDENV%"
    )
    if errorlevel 1 goto fail
)
set "PY=%BUILDENV%\Scripts\python.exe"
"%PY%" -m pip install --upgrade "pyinstaller>=6.16,<7" psutil "pypdf>=5,<7" "pywebview>=6.2,<7" "pythonnet>=3.2,<4"
if errorlevel 1 goto fail
"%PY%" -X utf8 -m unittest discover -s tests -v
if errorlevel 1 goto fail
"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed --name AIDevStudio --collect-all webview --collect-all pythonnet --hidden-import clr --hidden-import webview.platforms.winforms --hidden-import webview.platforms.edgechromium --icon studio.ico --add-data "config.json;." --add-data "config-lite.json;." --add-data "config-balanced.json;." --add-data "config-power.json;." --add-data "web;web" app_v5.py
if errorlevel 1 goto fail
"%PY%" -m PyInstaller --noconfirm --clean --onedir --console --name AIStudioWorker --icon studio.ico --add-data "config.json;." --add-data "config-lite.json;." --add-data "config-balanced.json;." --add-data "config-power.json;." --add-data "media_runtime_entry.py;." worker.py
if errorlevel 1 goto fail
if exist "dist\AIDevStudio\worker" rmdir /s /q "dist\AIDevStudio\worker"
if exist "dist\AIDevStudio\worker" goto fail
xcopy "dist\AIStudioWorker\*" "dist\AIDevStudio\worker\" /E /I /Y /Q
if errorlevel 1 goto fail
if not exist "dist\AIDevStudio\worker\AIStudioWorker.exe" goto fail
"%PY%" -X utf8 smoke_packaged.py "dist\AIDevStudio"
if errorlevel 1 goto fail
copy /Y INSTALL_MEDIA_RUNTIME.bat "dist\AIDevStudio\INSTALL_MEDIA_RUNTIME.bat" >nul
copy /Y README.md "dist\AIDevStudio\README.md" >nul
copy /Y RELEASE_NOTES.md "dist\AIDevStudio\RELEASE_NOTES.md" >nul
xcopy "docs\*" "dist\AIDevStudio\docs\" /E /I /Y /Q >nul
xcopy "media_workflows\*" "dist\AIDevStudio\media_workflows\" /E /I /Y /Q >nul
echo Build complete: dist\AIDevStudio\AIDevStudio.exe
echo Keep the entire AIDevStudio directory when sharing.
if /i not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo BUILD FAILED. Read the error above.
if /i not "%~1"=="--no-pause" pause
exit /b 1
