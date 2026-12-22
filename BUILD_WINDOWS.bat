@echo off
setlocal
cd /d "%~dp0"
echo ========================================
echo       SignDesk Windows Installer Build
echo ========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3.11+ is required. Install it from python.org and select "Add Python to PATH".
  pause
  exit /b 1
)
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo Python 3.11 or newer is required.
  pause
  exit /b 1
)
if not exist ".buildenv\Scripts\python.exe" py -3 -m venv .buildenv
call ".buildenv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto failed
pip install -r requirements.txt pyinstaller
if errorlevel 1 goto failed
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
pyinstaller --clean --noconfirm SignDesk.spec
if errorlevel 1 goto failed
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo.
  echo SignDesk.exe was built in the dist folder.
  echo To create the installer, install Inno Setup 6 from:
  echo https://jrsoftware.org/isinfo.php
  echo Then run this file again.
  pause
  exit /b 2
)
"%ISCC%" SignDesk_Setup.iss
if errorlevel 1 goto failed
echo.
echo SUCCESS! Installer is in the installer folder:
echo SignDesk_Setup_1.2.0.exe
pause
exit /b 0
:failed
echo.
echo BUILD FAILED. Read the error above.
pause
exit /b 1
