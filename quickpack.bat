@echo off
chcp 65001 >nul
echo ========================================
echo No Touch Fish One-Click Packaging
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [Error] Python not detected! Please install Python first.
    pause
    exit /b 1
)

REM Install dependencies
echo [1/5] Installing/Updating dependencies...
pip install -r requirements.txt -q
if %errorlevel% neq 0 (
    echo [Error] Failed to install dependencies!
    pause
    exit /b 1
)
echo [Done] Dependencies installed
echo.

REM Install PyInstaller
echo [2/5] Installing PyInstaller...
pip install pyinstaller -q
echo [Done] PyInstaller installed
echo.

REM Pre-download MediaPipe models
echo [3/5] Extracting MediaPipe models to resources...
python extract_models.py
if %errorlevel% neq 0 (
    echo [Error] Failed to extract models!
    pause
    exit /b 1
)
echo [Done] MediaPipe models extracted to resources directory
echo.

REM Clean old files
echo [4/5] Cleaning old files...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist
echo [Done] Cleaning completed
echo.

REM Package
echo [5/5] Starting packaging (may take 1-3 minutes)...
echo.

REM Use spec file for packaging (more reliable)
if exist "build_my_small.spec" (
    pyinstaller --clean build_my_small.spec
) else (
    echo [Warning] build.spec not found!
    pause
    exit /b 1
)

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo [Success] Packaging completed!
    echo ========================================
    echo.
    echo Executable: dist\FocusGuard.exe
    echo.
    echo Tips:
    echo - First launch may be slow (needs decompression)
    echo - You can copy the exe to any location
    echo - Recommended to distribute the entire dist folder
    echo.
    pause
    start dist
) else (
    echo.
    echo [Error] Packaging failed! Please check the error messages.
    pause
    exit /b 1
)
