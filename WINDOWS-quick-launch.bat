@echo off
setlocal EnableDelayedExpansion

title GIF Converter - Launcher

echo ================================
echo       GIF Converter
echo ================================
echo.

:: Check winget
where winget >nul 2>&1
if errorlevel 1 (
    echo [ERROR] winget is not installed.
    echo Please install App Installer from Microsoft Store.
    pause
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
exit /b 1

:python_found

:: Check Tkinter
"!PYTHON!" -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Tkinter is missing.
    echo Please reinstall Python with Tcl/Tk support.
    pause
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
    exit /b 1
)

echo.
echo [OK] All dependencies are available.
echo [INFO] Starting GIF Converter...
echo.

"!PYTHON!" gif_converter.py

if errorlevel 1 (
    echo.
    echo [ERROR] GIF Converter exited with an error.
    pause
)

exit /b

:error
echo.
echo [ERROR] Dependency installation failed.
pause
exit /b 1
