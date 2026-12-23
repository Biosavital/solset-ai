@echo off
title Solset Dev Launcher
echo ========================================
echo   Solset AI - Starting Development
echo ========================================
echo.

echo [1/2] Starting Backend (Django)...
start "Solset Backend" cmd /k "cd /d D:\solset-ir\source\backend && call .venv\Scripts\activate.bat && python manage.py runserver"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Frontend (Vite)...
start "Solset Frontend" cmd /k "cd /d D:\solset-ir\source\frontend && npm run dev"

echo.
echo ========================================
echo   Both servers are starting...
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo ========================================
echo.
echo   Press any key to close this launcher...
pause >nul