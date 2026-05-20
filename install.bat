@echo off
REM PitViper Installation Script (Windows)

echo ========================================
echo   PitViper IDE - Installation Script
echo ========================================
echo.

REM Check Python version
python --version
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip setuptools wheel

REM Install dependencies
echo Installing PitViper and dependencies...
pip install -r requirements.txt

echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo To start PitViper, run:
echo   venv\Scripts\activate.bat
echo   python -m pitviper
echo.
pause
