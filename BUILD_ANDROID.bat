@echo off
setlocal
cd /d "%~dp0android-companion"
where gradle >nul 2>nul
if errorlevel 1 (
 echo Open android-companion in Android Studio. Install SDK 35, use JDK 17 and Build ^> Build APK^(s^).
 echo Or install Gradle 8.9 and configure JAVA_HOME / ANDROID_HOME, then retry.
 pause
 exit /b 1
)
call gradle assembleDebug
if errorlevel 1 goto fail
if not exist "app\build\outputs\apk\debug\app-debug.apk" goto fail
if not exist "%~dp0android-output" mkdir "%~dp0android-output"
copy /y "app\build\outputs\apk\debug\app-debug.apk" "%~dp0android-output\Dev_Studio_Companion_V5_4.apk" >nul
if errorlevel 1 goto fail
echo APK READY: android-output\Dev_Studio_Companion_V5_4.apk
pause
exit /b 0
:fail
echo ANDROID BUILD FAILED. See Gradle error above.
pause
exit /b 1
