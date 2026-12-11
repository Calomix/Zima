@echo off
title Zima — Add to Startup
color 0A

echo.
echo  Adding Zima to Windows Startup...
echo.

:: Get the directory of this batch file
set "ZIMA_DIR=%~dp0"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT=%STARTUP_DIR%\Zima.bat"

:: Write a launcher into the Startup folder
(
echo @echo off
echo cd /d "%ZIMA_DIR%"
echo start pythonw zima.py
) > "%SHORTCUT%"

if exist "%SHORTCUT%" (
    echo  [OK] Zima will now start automatically when you log in.
    echo.
    echo       Startup file created at:
    echo       %SHORTCUT%
    echo.
    echo       To REMOVE it from startup, delete that file.
) else (
    echo  [ERROR] Could not write to Startup folder.
    echo          Try running this script as Administrator.
)

echo.
pause
