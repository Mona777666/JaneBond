@echo off
chcp 65001 >nul
setlocal

set "ROOT=%~dp0.."
set "GIT=%ROOT%\tools\PortableGit\cmd\git.exe"

if not exist "%GIT%" (
    echo [HIBA] Portable Git nem talalhato: %GIT%
    echo        Futtasd elobb a push elokesziteset, vagy telepits Git-et.
    pause
    exit /b 1
)

cd /d "%ROOT%"

if not exist ".git" (
    echo [HIBA] Nincs git repo ebben a mappaban.
    pause
    exit /b 1
)

echo.
echo  ========================================
echo   JaneBond v03 - GitHub feltoltes
echo   Repo: Mona777666/JaneBond
echo  ========================================
echo.
echo  A GitHub bejelentkezes ablak megjelenhet.
echo  Personal Access Token is hasznalhato jelszokent.
echo.

"%GIT%" remote remove origin 2>nul
"%GIT%" remote add origin https://github.com/Mona777666/JaneBond.git
"%GIT%" push -u origin main

if errorlevel 1 (
    echo.
    echo [HIBA] A feltoltes nem sikerult.
    echo        Ellenorizd a GitHub bejelentkezest / PAT jogosultsagot.
    pause
    exit /b 1
)

echo.
echo  Siker! https://github.com/Mona777666/JaneBond
echo.
pause
