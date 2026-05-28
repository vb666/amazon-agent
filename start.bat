@echo off
setlocal

echo ============================================
echo   Amazon Agent - Startup Script
echo ============================================
echo.

:: Check for .env file
if not exist ".env" (
    echo [WARN] .env file not found. Copying from .env.example...
    copy .env.example .env
)

:: Check if Docker is available
docker info >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [INFO] Docker detected. Starting with docker-compose...
    echo.
    docker-compose up --build
    goto :end
)

echo [INFO] Docker not available. Starting services directly...
echo.

:: Check Python
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.11+
    pause
    goto :end
)

:: Check Node
node --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Node.js not found. Please install Node.js 18+
    pause
    goto :end
)

:: Start backend
echo [1/2] Starting backend (port 2001)...
start "Amazon Agent Backend" cmd /k "cd project\backend && python -m uvicorn main:app --reload --host 0.0.0.0 --port 2001"

:: Wait a moment for backend to initialize
timeout /t 3 /nobreak >nul

:: Start frontend
echo [2/2] Starting frontend (port 1003)...
start "Amazon Agent Frontend" cmd /k "cd project\frontend && npm run dev"

echo.
echo ============================================
echo   Services started!
echo   - Backend:  http://localhost:2001
echo   - Frontend: http://localhost:1003
echo   - API Docs: http://localhost:2001/docs
echo ============================================
echo.
echo Press any key to close this window...
pause >nul

:end
