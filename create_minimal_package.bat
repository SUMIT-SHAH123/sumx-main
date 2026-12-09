@echo off
title Create Minimal Deployment Package
cd /d "%~dp0"

echo ========================================================
echo   Creating Minimal Package (Under 100 Files)
echo ========================================================
echo.

set SOURCE=%CD%
set TARGET=%CD%\..\keyuath_minimal

echo Source: %SOURCE%
echo Target: %TARGET%
echo.

REM Create target directory
if exist "%TARGET%" (
    echo Removing old package...
    rmdir /s /q "%TARGET%"
)
mkdir "%TARGET%"

echo [1/5] Copying root files...
copy /Y app.py "%TARGET%\" >nul
copy /Y wsgi.py "%TARGET%\" >nul
copy /Y requirements.txt "%TARGET%\" >nul
copy /Y Procfile "%TARGET%\" >nul
copy /Y render.yaml "%TARGET%\" >nul
echo ✓ Root files copied (5 files)

echo.
echo [2/5] Creating backend directories...
mkdir "%TARGET%\backend"
mkdir "%TARGET%\backend\routes"
mkdir "%TARGET%\backend\templates"
mkdir "%TARGET%\backend\static"
mkdir "%TARGET%\backend\static\css"
mkdir "%TARGET%\backend\static\js"
echo ✓ Directories created

echo.
echo [3/5] Copying backend Python files...
copy /Y backend\__init__.py "%TARGET%\backend\" >nul
copy /Y backend\server.py "%TARGET%\backend\" >nul
copy /Y backend\database.py "%TARGET%\backend\" >nul
copy /Y backend\crypto_utils.py "%TARGET%\backend\" >nul
copy /Y backend\storage_manager.py "%TARGET%\backend\" >nul
echo ✓ Backend core files copied (5 files)

echo.
echo [4/5] Copying backend routes...
copy /Y backend\routes\__init__.py "%TARGET%\backend\routes\" >nul 2>&1
copy /Y backend\routes\api_v1.py "%TARGET%\backend\routes\" >nul
copy /Y backend\routes\admin_api.py "%TARGET%\backend\routes\" >nul
echo ✓ Routes copied (3 files)

echo.
echo [5/5] Copying templates and static files...
copy /Y backend\templates\dashboard.html "%TARGET%\backend\templates\" >nul
copy /Y backend\static\SUMX.png "%TARGET%\backend\static\" >nul
copy /Y backend\static\css\dashboard.css "%TARGET%\backend\static\css\" >nul
copy /Y backend\static\js\dashboard.js "%TARGET%\backend\static\js\" >nul
echo ✓ Templates and static files copied (4 files)

echo.
echo ========================================================
echo   ✅ Minimal Package Created Successfully!
echo ========================================================
echo.
echo 📁 Location: %TARGET%
echo 📊 Total Files: ~18 (well under 100 limit)
echo.
echo Next Steps:
echo 1. Open folder: %TARGET%
echo 2. Compress to ZIP (optional)
echo 3. Upload to Render
echo.
echo Opening folder...
explorer "%TARGET%"

pause
