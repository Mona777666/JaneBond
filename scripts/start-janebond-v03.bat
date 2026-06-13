@echo off
chcp 65001 >nul
setlocal

set "ROOT=%~dp0.."
cd /d "%ROOT%"

echo.
echo  ========================================
echo   JaneBond v03 - Telekom Sales Coach
echo   One UI - Chat ^(Groq^) / Hang ^(Gemini^) - 10 persona
echo  ========================================
echo.

set "PY=python"
where python >nul 2>&1
if errorlevel 1 (
    if exist "backend\.venv\Scripts\python.exe" (
        set "PY=backend\.venv\Scripts\python.exe"
    ) else (
        echo [HIBA] Python nincs telepitve.
        echo        Telepites: https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

if not exist "backend\.venv" (
    echo Virtualis kornyezet letrehozasa...
    %PY% -m venv backend\.venv
)

call backend\.venv\Scripts\activate.bat
python -m pip install -q -r backend\requirements.txt

set JANEBOND_ROOT=%CD%
set SCENARIOS_DIR=%CD%\data\scenarios
set SCRIPTS_DIR=%CD%\data\scripts
set STATIC_DIR=%CD%\frontend\public

if exist "%CD%\groq.env" (
    echo Groq konfiguracio betoltese: groq.env
    for /f "usebackq eol=# tokens=1,* delims==" %%a in ("%CD%\groq.env") do (
        if not "%%a"=="" set "%%a=%%b"
    )
)

if exist "%CD%\gemini.env" (
    echo Gemini konfiguracio betoltese: gemini.env
    for /f "usebackq eol=# tokens=1,* delims==" %%a in ("%CD%\gemini.env") do (
        if not "%%a"=="" set "%%a=%%b"
    )
)

echo.
echo  Inditas: http://localhost:8002
echo  Chat mod: %CHAT_MODE%
if "%CHAT_MODE%"=="groq" (
    echo  Chat ugyfel valasz: Groq API ^(magyar^)
) else (
    echo  Chat ugyfel valasz: beepitett szimulator
)
if defined GEMINI_API_KEY (
    echo  Hang szimulacio: Gemini API ^(Google AI Studio^)
) else (
    echo  Hang szimulacio: GEMINI_API_KEY hianyzik ^(gemini.env^)
)
echo  (v1: 8000, v02: 8001 – v03: 8002)
echo  Bezaras: Ctrl+C ebben az ablakban
echo.

start "" http://localhost:8002
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8002

pause
