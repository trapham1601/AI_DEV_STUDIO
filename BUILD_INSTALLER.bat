@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
chcp 65001 >nul
if not exist "AI_DEV_STUDIO.iss" goto wrongfolder
if not exist "BUILD_WINDOWS.bat" goto wrongfolder
set "ISCC="
rem Optional override: set ISCC_EXE to the full path before launching.
if defined ISCC_EXE set "ISCC=%ISCC_EXE%"
if defined ISCC set "ISCC=%ISCC:"=%"
if defined ISCC if exist "%ISCC%\ISCC.exe" set "ISCC=%ISCC%\ISCC.exe"
if defined ISCC if not exist "%ISCC%" set "ISCC="
if defined ISCC goto found
for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%I"
if defined ISCC goto found
if exist "%~dp0FIND_INNO_SETUP.ps1" for /f "usebackq delims=" %%I in (`powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0FIND_INNO_SETUP.ps1" 2^>nul`) do if not defined ISCC set "ISCC=%%I"
if defined ISCC if not exist "%ISCC%" set "ISCC="
if defined ISCC goto found
:manual
 echo.
 echo Inno Setup compiler was not detected automatically.
 echo Open Start Menu, find Inno Setup Compiler, right-click and choose Open file location.
 echo Find ISCC.exe in the installation folder, then copy its full path.
 echo You can also paste the path of the installation folder itself.
 echo Press Enter without a path to cancel.
 set "ISCC="
 set /p "ISCC=ISCC.exe path: "
 if not defined ISCC goto fail
 set "ISCC=%ISCC:"=%"
 if exist "%ISCC%\ISCC.exe" set "ISCC=%ISCC%\ISCC.exe"
 if not exist "%ISCC%" goto manual
:found
 for %%I in ("%ISCC%") do if /i not "%%~nxI"=="ISCC.exe" goto manual
 if not exist "%ISCC%" goto manual
 echo Found Inno Setup compiler: "%ISCC%"
 call BUILD_WINDOWS.bat --no-pause
 if errorlevel 1 goto fail
 "%ISCC%" "AI_DEV_STUDIO.iss"
 if errorlevel 1 goto fail
 if not exist "installer\AI_Dev_Studio_V5_Setup.exe" goto fail
 echo.
 echo INSTALLER READY: installer\AI_Dev_Studio_V5_Setup.exe
 echo Run Setup to install outside the source folder.
 pause
 exit /b 0
:wrongfolder
 echo Copy this patch into the AI Dev Studio source folder first.
:fail
 echo INSTALLER BUILD FAILED. See details above.
 pause
 exit /b 1
