@echo off
setlocal
cd /d "%~dp0"

set "PY=py -3"
%PY% --version >nul 2>&1 || set "PY=python"
%PY% --version >nul 2>&1 || (echo Python 3 was not found. Install it from python.org and try again. & goto :fail)

for %%F in (src\main.py game.ico) do if not exist "%%F" (echo %%F must be in the same folder as this batch file. & goto :fail)

echo Creating a clean build environment...
if exist ".buildenv" rmdir /s /q ".buildenv"
%PY% -m venv .buildenv || goto :fail
set "VPY=.buildenv\Scripts\python.exe"

echo Installing PyQt6 and PyInstaller...
%VPY% -m pip install PyQt6 pyinstaller || goto :fail

echo Checking that PyQt6 loads...
%VPY% -c "from PyQt6 import QtCore, QtGui, QtWidgets; print('Qt', QtCore.qVersion())" || (echo PyQt6 itself cannot load on this PC, so the .exe would not work either. & goto :fail)

echo Building, this takes a minute. Output goes to build_log.txt
%VPY% -m PyInstaller --noconfirm --clean --onefile --windowed --name "JFS Studio" --icon game.ico --hidden-import pkgutil --collect-binaries PyQt6 --paths src src\main.py > build_log.txt 2>&1 || (type build_log.txt & goto :fail)
findstr /c:"Library not found" build_log.txt

echo.
echo Done: "%~dp0dist\JFS Studio.exe"
pause
exit /b 0

:fail
echo.
echo Build failed.
pause
exit /b 1
