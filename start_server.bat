@echo off
title SUM X Xiter Auth — Server
cd /d "%~dp0"

echo ========================================================
echo   SUM X Xiter Auth - Server Startup
echo ========================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo [1/2] Python Version:
python --version
echo.

echo [2/2] Starting SUM X Xiter Auth Core Server...
echo ========================================================
echo.
echo Server will start at: http://127.0.0.1:5000
echo Press Ctrl+C to stop the server
echo.
python backend/server.py

echo.
echo ========================================================
echo   Server stopped.
echo ========================================================
pause
