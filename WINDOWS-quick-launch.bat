@echo off
setlocal EnableDelayedExpansion
pushd "%~dp0converter"

title Media Converter - Launcher

echo ================================
echo       Media Converter
echo ================================
echo.

:: Check winget
where winget >nul 2>&1
if errorlevel 1 (
    echo [ERROR] winget is not installed.
    echo Please install App Installer from Microsoft Store.
    pause
    popd
    exit /b 1
)

:: Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo [INFO] Python not found. Installing...
    winget install --id Python.Python.3.13 -e --accept-package-agreements --accept-source-agreements
    if errorlevel 1 goto error
)

:: Refresh PATH for current session
for /f "delims=" %%i in ('where python 2^>nul') do (
    set "PYTHON=%%i"
    goto python_found
)

echo [ERROR] Python installation failed or PATH is not updated.
echo Restart the terminal and try again.
pause
popd
exit /b 1

:python_found

:: Check Tkinter
"!PYTHON!" -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Tkinter is missing.
    echo Please reinstall Python with Tcl/Tk support.
    pause
    popd
    exit /b 1
)

:: Check FFmpeg
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [INFO] FFmpeg not found. Installing...
    winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
    if errorlevel 1 goto error
)

:: Verify FFmpeg
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [ERROR] FFmpeg was installed but is not available in PATH.
    echo Restart the terminal and try again.
    pause
    popd
    exit /b 1
)

:: Create an isolated Python environment for application dependencies
if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating the application Python environment...
    "!PYTHON!" -m venv .venv
    if errorlevel 1 goto error
)
set "APP_PYTHON=%CD%\.venv\Scripts\python.exe"

:: Install drag-and-drop support when missing
"!APP_PYTHON!" -c "import tkinterdnd2" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing Python dependencies...
    "!APP_PYTHON!" -m pip install -r requirements.txt
    if errorlevel 1 goto error
)

echo.
echo [OK] All dependencies are available.
echo [INFO] Starting Media Converter...
echo.

"!APP_PYTHON!" gif_converter.py

if errorlevel 1 (
    echo.
    echo [ERROR] Media Converter exited with an error.
    pause
)

popd
exit /b

:error
echo.
echo [ERROR] Dependency installation failed.
pause
popd
exit /b 1
