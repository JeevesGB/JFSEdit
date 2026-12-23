@echo off
setlocal
cd /d "%~dp0"

set "BUILD_DIR=%~dp0Builds"
set "VENV_DIR=%BUILD_DIR%\.buildenv"
set "LOG_FILE=%BUILD_DIR%\build_log.txt"

set "PY=py -3"
%PY% --version >nul 2>&1 || set "PY=python"
%PY% --version >nul 2>&1 || (echo Python 3 was not found. Install it from python.org and try again. & goto :fail)

for %%F in (src\main.py game.ico) do if not exist "%%F" (echo %%F must be in the same folder as this batch file. & goto :fail)

if not exist "%BUILD_DIR%" mkdir "%BUILD_DIR%"

echo Creating a clean build environment...
if exist "%VENV_DIR%" rmdir /s /q "%VENV_DIR%"
%PY% -m venv "%VENV_DIR%" || goto :fail
set "VPY=%VENV_DIR%\Scripts\python.exe"

echo Installing PyQt6 and PyInstaller...
%VPY% -m pip install PyQt6 pyinstaller || goto :fail

echo Checking that PyQt6 loads...
%VPY% -c "from PyQt6 import QtCore, QtGui, QtWidgets; print('Qt', QtCore.qVersion())" || (echo PyQt6 itself cannot load on this PC, so the .exe would not work either. & goto :fail)

echo Building, this takes a minute. Output goes to %LOG_FILE%
%VPY% -m PyInstaller --noconfirm --clean --onefile --windowed --name "JFS Editor" --icon "%CD%\game.ico" --hidden-import pkgutil --collect-binaries PyQt6 --add-data "%CD%\src\jfs_studio\themes;jfs_studio\themes" --paths src --distpath "%BUILD_DIR%\dist" --workpath "%BUILD_DIR%\build" --specpath "%BUILD_DIR%" src\main.py > "%LOG_FILE%" 2>&1 || (type "%LOG_FILE%" & goto :fail)
findstr /c:"Library not found" "%LOG_FILE%"

echo.
echo Done: "%BUILD_DIR%\dist\JFS Editor.exe"
pause
exit /b 0

:fail
echo.
echo Build failed.
pause
exit /b 1
