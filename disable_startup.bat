@echo off
setlocal

set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT_PATH=%STARTUP_DIR%\ULTRON 7.0.lnk"

if exist "%SHORTCUT_PATH%" (
    del /f /q "%SHORTCUT_PATH%"
    if errorlevel 1 (
        echo [ERROR] Could not remove "%SHORTCUT_PATH%".
        exit /b 1
    )
    echo [SUCCESS] Startup disabled: removed "%SHORTCUT_PATH%"
) else (
    echo [INFO] Startup shortcut not found; already disabled.
)

exit /b 0
