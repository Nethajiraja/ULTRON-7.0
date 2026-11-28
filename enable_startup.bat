@echo off
setlocal

set "TARGET_DIR=%~dp0"
if exist "%~dp0ULTRON.exe" (
    set "EXE_PATH=%~dp0ULTRON.exe"
    set "WORK_DIR=%~dp0"
) else if exist "%~dp0dist\ULTRON_7.0\ULTRON.exe" (
    set "EXE_PATH=%~dp0dist\ULTRON_7.0\ULTRON.exe"
    set "WORK_DIR=%~dp0dist\ULTRON_7.0"
) else (
    echo [ERROR] ULTRON.exe not found. Run build.bat first.
    exit /b 1
)

if "%WORK_DIR:~-1%"=="\" set "WORK_DIR=%WORK_DIR:~0,-1%"

set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT_PATH=%STARTUP_DIR%\ULTRON 7.0.lnk"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$ws = New-Object -ComObject WScript.Shell; " ^
    "$sc = $ws.CreateShortcut('%SHORTCUT_PATH%'); " ^
    "$sc.TargetPath = '%EXE_PATH%'; " ^
    "$sc.WorkingDirectory = '%WORK_DIR%'; " ^
    "$sc.Description = 'ULTRON 7.0 Personal AI Assistant'; " ^
    "$sc.Save()"

if errorlevel 1 (
    echo [ERROR] Failed to create Windows Startup shortcut.
    exit /b 1
)

echo [SUCCESS] Startup enabled: "%SHORTCUT_PATH%" targets "%EXE_PATH%"
exit /b 0
