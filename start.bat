@echo off
title AI Mock Interview System - Launcher
echo ============================================================
echo   PrepPulse AI - Mock Interview & Placement Readiness
echo ============================================================
echo.

start "Backend - FastAPI (8000)" cmd /k "cd /d "%~dp0backend" && python -m uvicorn app.main:app --reload --port 8000"
timeout /t 2 /nobreak >nul
start "Frontend - React Vite (5173)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo Both servers are starting!
echo   Frontend : http://localhost:5173
echo   API Docs : http://127.0.0.1:8000/docs
echo.
pause
