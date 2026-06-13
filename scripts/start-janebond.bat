@echo off
chcp 65001 >nul
setlocal

set "ROOT=%~dp0.."
cd /d "%ROOT%"

echo.
echo  ========================================
echo   JaneBond - Sales Trening Szimulator
echo   Mod: beepitett szimulacio (Ollama nelkul)
echo  ========================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [HIBA] Python nincs telepitve.
    echo        Telepites: https://www.python.org/downloads/
    echo        Pipald be az "Add Python to PATH" opciot!
    pause
    exit /b 1
)

if not exist "backend\.venv" (
    echo Virtualis kornyezet letrehozasa...
    python -m venv backend\.venv
)

call backend\.venv\Scripts\activate.bat
pip install -q -r backend\requirements.txt

set CHAT_MODE=simulate
set JANEBOND_ROOT=%CD%
set SCENARIOS_DIR=%CD%\data\scenarios
set SCRIPTS_DIR=%CD%\data\scripts
set STATIC_DIR=%CD%\frontend\public

echo.
echo  Inditas: http://localhost:8000
echo  Bezaras: Ctrl+C ebben az ablakban
echo.

start "" http://localhost:8000
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000

pause