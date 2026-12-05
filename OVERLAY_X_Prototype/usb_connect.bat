@echo off
echo Checking ADB...
adb version
if errorlevel 1 (
  echo ADB not found. Install Android SDK Platform Tools and add adb to PATH.
  pause
  exit /b 1
)
adb devices
echo.
echo Make sure USB debugging is enabled and this PC is authorised on your phone.
adb reverse tcp:8765 tcp:8765
if errorlevel 1 (
  echo ADB reverse failed. Check the phone authorisation prompt.
) else (
  echo USB tunnel ready. Open http://127.0.0.1:8765 on your phone.
)
pause
