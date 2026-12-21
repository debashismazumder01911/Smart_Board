@echo off
setlocal EnableDelayedExpansion
title Smart Board Pro ICT - One-Click Installer
cd /d "%~dp0"

if exist "%~dp0source\main.py" (
    set "APP_DIR=%~dp0source"
) else (
    set "APP_DIR=%~dp0"
)
cd /d "%APP_DIR%"

echo ============================================================
echo   Smart Board Pro ICT - Smart Board Setup and Launcher
echo ============================================================
echo.

set "PY_EXE="

:: 1. Check standard Python installations first (bypassing Windows Store stub)
for %%P in (
    "%LocalAppData%\Programs\Python\Python315\python.exe"
    "%LocalAppData%\Programs\Python\Python314\python.exe"
    "%LocalAppData%\Programs\Python\Python313\python.exe"
    "%LocalAppData%\Programs\Python\Python312\python.exe"
    "%LocalAppData%\Programs\Python\Python311\python.exe"
    "%LocalAppData%\Programs\Python\Python310\python.exe"
    "%ProgramFiles%\Python315\python.exe"
    "%ProgramFiles%\Python314\python.exe"
    "%ProgramFiles%\Python313\python.exe"
    "%ProgramFiles%\Python312\python.exe"
    "%ProgramFiles%\Python311\python.exe"
    "%ProgramFiles%\Python310\python.exe"
) do (
    if not defined PY_EXE if exist "%%~P" (
        "%%~P" -c "import sys" >nul 2>&1
        if not errorlevel 1 set "PY_EXE=%%~P"
    )
)

if defined PY_EXE goto :FOUND_PYTHON

:: 2. Check Python Launcher (py)
for /f "delims=" %%I in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do (
    if not defined PY_EXE set "PY_EXE=%%I"
)
if defined PY_EXE goto :FOUND_PYTHON

:: 3. Check PATH python only if it is NOT the Microsoft Store WindowsApps alias
for /f "delims=" %%I in ('where python 2^>nul') do (
    echo "%%~I" | findstr /I "WindowsApps" >nul
    if errorlevel 1 (
        "%%~I" -c "import sys" >nul 2>&1
        if not errorlevel 1 if not defined PY_EXE set "PY_EXE=%%~I"
    )
)
if defined PY_EXE goto :FOUND_PYTHON

:: 4. Install Python 3.11 automatically via winget or direct python.org download
echo [1/4] Real Python not found. Installing Python 3.11 automatically...
echo       Bypassing Microsoft Store stub...

where winget >nul 2>&1
if not errorlevel 1 (
    winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements --silent
)
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
    set "PY_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
    goto :FOUND_PYTHON
)

echo Downloading official Python 3.11.9 installer from python.org...
set "PY_INSTALLER=%TEMP%\python-3.11.9-amd64.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile $env:PY_INSTALLER"

if exist "%PY_INSTALLER%" (
    echo Installing Python 3.11.9 silently... Please wait 1-2 minutes...
    start /wait "" "%PY_INSTALLER%" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
    del /f /q "%PY_INSTALLER%" >nul 2>&1
)

if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
    set "PY_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
    goto :FOUND_PYTHON
)

echo.
echo ERROR: Could not install Python automatically.
echo Please download and install Python 3.11 from https://www.python.org/downloads/windows/
echo Check "Add python.exe to PATH" during install, then run this file again.
pause
exit /b 1

:FOUND_PYTHON
echo Using Python: "%PY_EXE%"
echo.

if not exist "%APP_DIR%\.venv\Scripts\python.exe" (
    echo [2/4] Creating local application environment...
    "%PY_EXE%" -m venv "%APP_DIR%\.venv"
    if errorlevel 1 (
        echo Failed to create virtual environment.
        pause
        exit /b 1
    )
)

set "VENV_PY=%APP_DIR%\.venv\Scripts\python.exe"
set "VENV_PYW=%APP_DIR%\.venv\Scripts\pythonw.exe"

echo [3/4] Installing PySide6 and required desktop libraries...
"%VENV_PY%" -m pip install --upgrade pip >nul 2>&1
"%VENV_PY%" -m pip install -r "%APP_DIR%\requirements.txt"
if errorlevel 1 (
    echo.
    echo Failed to install dependencies. Please check your internet connection and try again.
    pause
    exit /b 1
)

echo [4/4] Creating Desktop Shortcut for Smart Board Pro ICT...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $desk = [Environment]::GetFolderPath('Desktop'); $s = $ws.CreateShortcut((Join-Path $desk 'Smart Board Pro ICT.lnk')); $s.TargetPath = $env:VENV_PYW; $s.Arguments = ('\"' + (Join-Path $env:APP_DIR 'main.py') + '\"'); $s.WorkingDirectory = $env:APP_DIR; $s.Save()"

echo.
echo Setup complete! Launching Smart Board Pro ICT...
start "" "%VENV_PYW%" "%APP_DIR%\main.py"
endlocal
