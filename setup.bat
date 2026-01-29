@echo off
REM Setup script for Karaoke Maker (Windows)

echo =========================================
echo Karaoke Maker - Setup Script
echo =========================================
echo.

REM Check Python version
echo Checking Python version...
python --version
if errorlevel 1 (
    echo Error: Python not found!
    echo Please install Python 3.8 or higher from python.org
    pause
    exit /b 1
)

REM Check if FFmpeg is installed
echo.
echo Checking for FFmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo Error: FFmpeg not found!
    echo.
    echo Please install FFmpeg:
    echo   1. Download from https://ffmpeg.org/download.html
    echo   2. Extract the archive
    echo   3. Add the bin folder to your PATH
    echo.
    pause
    exit /b 1
) else (
    echo FFmpeg found!
)

REM Create virtual environment
echo.
echo Creating virtual environment...
if not exist venv (
    python -m venv venv
    echo Virtual environment created
) else (
    echo Virtual environment already exists
)

REM Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo.
echo Installing dependencies (this may take a while)...
pip install -r requirements.txt

REM Create default background
echo.
echo Creating default background image...
python create_default_background.py

REM Create output directory
if not exist output mkdir output

echo.
echo =========================================
echo Setup complete!
echo =========================================
echo.
echo To run the application:
echo   1. Activate virtual environment: venv\Scripts\activate.bat
echo   2. Run: python main.py
echo.
echo Or simply run: run.bat
echo.
pause
