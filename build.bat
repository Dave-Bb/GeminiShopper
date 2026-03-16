@echo off
REM GeminiShop Build Script
REM This script builds the executable using PyInstaller

echo ============================================
echo    GeminiShop Build Script
echo ============================================
echo.

REM Check if virtual environment is activated
if not defined VIRTUAL_ENV (
    echo NOTE: No virtual environment detected.
    echo Tip: For best results, consider using: python -m venv venv
    echo Continuing with system Python...
    echo.
)

echo [1/4] Cleaning previous build artifacts...
if exist "build" (
    rmdir /s /q "build"
    echo       Removed build folder
)
if exist "dist\GeminiShop" (
    rmdir /s /q "dist\GeminiShop"
    echo       Removed dist\GeminiShop folder
)
echo.

echo [2/4] Installing/updating PyInstaller...
python -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo ERROR: Failed to install PyInstaller
    pause
    exit /b 1
)
echo.

echo [3/4] Building executable with PyInstaller...
echo       This may take 5-10 minutes on first build...
echo.
python -m PyInstaller GeminiShop.spec
if errorlevel 1 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)
echo.

echo [4/4] Build complete!
echo.
echo ============================================
echo    Build Summary
echo ============================================
echo Executable location: dist\GeminiShop\GeminiShop.exe
echo.
echo To run the application:
echo   cd dist\GeminiShop
echo   GeminiShop.exe
echo.
echo To distribute:
echo   Zip the entire dist\GeminiShop folder
echo ============================================
echo.

set /p OPEN="Open the dist folder? (y/n): "
if /i "%OPEN%"=="y" (
    explorer "dist\GeminiShop"
)

echo.
echo Done!
pause
