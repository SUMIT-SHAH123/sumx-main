@echo off
title SUM X Xiter Auth — Dependency Setup
cd /d "%~dp0"

echo ========================================================
echo   SUM X Xiter Auth - Dependency Installation
echo ========================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH!
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    pause
    exit /b 1
)

echo [Step 1/3] Python Version:
python --version
echo.

echo [Step 2/3] Upgrading pip...
python -m pip install --upgrade pip
echo.

echo [Step 3/3] Installing required packages...
echo This may take a few minutes on first run...
echo.
python -m pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ========================================================
    echo   [ERROR] Installation failed!
    echo ========================================================
    echo.
    echo Possible solutions:
    echo 1. Run this script as Administrator
    echo 2. Check your internet connection
    echo 3. Try: python -m pip install Flask flask-cors gunicorn requests psycopg2-binary
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================================
echo   ✓ All dependencies installed successfully!
echo ========================================================
echo.
echo You can now run: start_server.bat
echo.
pause
