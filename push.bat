@echo off
chcp 65001 >nul
title Solset AI - Push to GitHub

cd /d D:\solset-ir\source

echo ========================================
echo   Solset AI - Push to GitHub
echo ========================================
echo.

echo [1/3] Checking changes...
git status --short

echo.
echo [2/3] Staging files...
git add .

if "%~1"=="" (
    set /p MSG="Commit message (or Enter for default): "
) else (
    set MSG=%~1
)
if "%MSG%"=="" set MSG=Update: %date% %time%

echo.
echo [3/3] Committing and pushing...
git commit -m "%MSG%"
if errorlevel 1 (
    echo.
    echo No changes to commit.
    goto :end
)
git push origin main

echo.
echo ========================================
echo   Done.
echo ========================================
:end
echo.
pause