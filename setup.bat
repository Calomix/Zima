@echo off
title Zima Setup
color 0A

echo.
echo  ============================================
echo   Zima  Setup  ^|  Windows
echo  ============================================
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Download it from https://www.python.org/downloads/
    echo         Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)

echo [1/4] Upgrading pip...
python -m pip install --upgrade pip --quiet

echo [2/4] Installing core dependencies...
pip install openai SpeechRecognition edge-tts pygame requests pystray Pillow --quiet

echo [3/4] Installing PyAudio (microphone support)...
pip install pyaudio --quiet
if %errorlevel% neq 0 (
    echo       PyAudio direct install failed. Trying pipwin fallback...
    pip install pipwin --quiet
    pipwin install pyaudio --quiet
    if %errorlevel% neq 0 (
        echo [WARN] PyAudio could not be installed automatically.
        echo        Download the correct .whl for your Python version from:
        echo        https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
        echo        Then run:  pip install path\to\PyAudio-* .whl
    )
)

echo.
echo [4/4] Setting your Moonshot API key...
echo.
echo  You need a free API key from https://platform.moonshot.cn
echo.
set /p APIKEY="  Paste your Moonshot API key here: "
if "%APIKEY%"=="" (
    echo [WARN] No key entered. Set MOONSHOT_API_KEY manually in System Environment Variables.
) else (
    setx MOONSHOT_API_KEY "%APIKEY%" >nul
    echo  API key saved to environment variables.
)

echo.
echo  ============================================
echo   Setup complete!
echo.
echo   To run Zima:        python zima.py
echo   To run at startup:  run add_to_startup.bat
echo  ============================================
echo.
pause
