@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo Python not found. Install it from https://www.python.org/downloads/ and check "Add Python to PATH".
    echo Python nao encontrado. Instale em https://www.python.org/downloads/ e marque "Add Python to PATH".
    pause
    exit /b 1
)
if not exist ".installed" (
    echo Installing what Sentinela FPS needs, first time only...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Something went wrong during installation.
        pause
        exit /b 1
    )
    echo ok> .installed
)
start "" pythonw main.py
