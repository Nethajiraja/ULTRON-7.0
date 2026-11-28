@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

set "PYTHON_EXE=%~dp0venv313\Scripts\python.exe"
set "DIST_DIR=%~dp0dist\ULTRON_7.0"
set "BACKUP_DIR=%~dp0build\_preserve"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] venv313 Python not found at "%PYTHON_EXE%"
    exit /b 1
)

powershell -NoProfile -Command "if (Get-Process -Name 'ULTRON' -ErrorAction SilentlyContinue) { exit 1 }" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] ULTRON.exe is currently running. Close ULTRON before rebuilding.
    exit /b 1
)

echo ==================================================
echo   Building ULTRON 7.0 Desktop Application (onedir)
echo ==================================================

REM Preserve existing runtime database and private .env across rebuilds
if exist "%BACKUP_DIR%" rmdir /s /q "%BACKUP_DIR%"
if exist "%DIST_DIR%\database" (
    echo Preserving existing dist database...
    mkdir "%BACKUP_DIR%\database" >nul 2>&1
    xcopy /e /i /y "%DIST_DIR%\database" "%BACKUP_DIR%\database" >nul
)
if exist "%DIST_DIR%\.env" (
    echo Preserving existing dist .env...
    mkdir "%BACKUP_DIR%" >nul 2>&1
    copy /y "%DIST_DIR%\.env" "%BACKUP_DIR%\.env" >nul
)

if exist "%~dp0build\ULTRON" rmdir /s /q "%~dp0build\ULTRON"
if exist "%DIST_DIR%" rmdir /s /q "%DIST_DIR%"

"%PYTHON_EXE%" -m PyInstaller --noconfirm --clean "%~dp0ULTRON.spec"
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    exit /b 1
)

REM Ensure required external directories exist beside ULTRON.exe
if not exist "%DIST_DIR%\assets" mkdir "%DIST_DIR%\assets"
if not exist "%DIST_DIR%\database" mkdir "%DIST_DIR%\database"
if not exist "%DIST_DIR%\logs" mkdir "%DIST_DIR%\logs"

REM Copy static assets beside ULTRON.exe
xcopy /e /i /y "%~dp0assets" "%DIST_DIR%\assets" >nul

REM Restore preserved database or seed from project database without overwriting
if exist "%BACKUP_DIR%\database" (
    xcopy /e /i /y "%BACKUP_DIR%\database" "%DIST_DIR%\database" >nul
) else if exist "%~dp0database" (
    echo Seeding initial database and settings from project folder...
    xcopy /e /i /y "%~dp0database" "%DIST_DIR%\database" >nul
)

REM Restore preserved .env or copy project .env beside ULTRON.exe (never bundled inside exe)
if exist "%BACKUP_DIR%\.env" (
    copy /y "%BACKUP_DIR%\.env" "%DIST_DIR%\.env" >nul
) else if exist "%~dp0.env" (
    echo Copying local .env beside ULTRON.exe...
    copy /y "%~dp0.env" "%DIST_DIR%\.env" >nul
) else (
    echo [WARNING] No .env file found. Create "%DIST_DIR%\.env" before launching ULTRON.exe.
)

REM Include startup helper scripts in distribution folder
if exist "%~dp0enable_startup.bat" copy /y "%~dp0enable_startup.bat" "%DIST_DIR%\enable_startup.bat" >nul
if exist "%~dp0disable_startup.bat" copy /y "%~dp0disable_startup.bat" "%DIST_DIR%\disable_startup.bat" >nul

if exist "%BACKUP_DIR%" rmdir /s /q "%BACKUP_DIR%"

if not exist "%DIST_DIR%\ULTRON.exe" (
    echo [ERROR] Expected executable missing: "%DIST_DIR%\ULTRON.exe"
    exit /b 1
)

for %%F in ("%DIST_DIR%\ULTRON.exe") do set "EXE_SIZE=%%~zF"
if !EXE_SIZE! LSS 1000000 (
    echo [ERROR] Built ULTRON.exe looks corrupted ^(size=!EXE_SIZE! bytes^).
    exit /b 1
)

echo.
echo [SUCCESS] Build complete: "%DIST_DIR%\ULTRON.exe" ^(!EXE_SIZE! bytes^)
exit /b 0
