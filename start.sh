#!/bin/bash

echo "============================================"
echo "  Amazon Agent - Startup Script"
echo "============================================"
echo ""

# Check for .env file
if [ ! -f ".env" ]; then
    echo "[WARN] .env file not found. Copying from .env.example..."
    cp .env.example .env
fi

# Check if Docker is available
if command -v docker &> /dev/null && docker info &> /dev/null; then
    echo "[INFO] Docker detected. Starting with docker-compose..."
    echo ""
    docker-compose up --build
    exit 0
fi

echo "[INFO] Docker not available. Starting services directly..."
echo ""

# Check Python
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "[ERROR] Python not found. Please install Python 3.11+"
    exit 1
fi

PYTHON=python3
command -v python3 &> /dev/null || PYTHON=python

# Check Node
if ! command -v node &> /dev/null; then
    echo "[ERROR] Node.js not found. Please install Node.js 18+"
    exit 1
fi

# Start backend
echo "[1/2] Starting backend (port 2001)..."
cd project/backend
$PYTHON -m uvicorn main:app --reload --host 0.0.0.0 --port 2001 &
BACKEND_PID=$!
cd ../..

# Wait for backend to initialize
sleep 3

# Start frontend
echo "[2/2] Starting frontend (port 1003)..."
cd project/frontend
npm run dev &
FRONTEND_PID=$!
cd ../..

echo ""
echo "============================================"
echo "  Services started!"
echo "  - Backend:  http://localhost:2001"
echo "  - Frontend: http://localhost:1003"
echo "  - API Docs: http://localhost:2001/docs"
echo "============================================"
echo ""
echo "Press Ctrl+C to stop all services"

# Trap Ctrl+C to stop both services
trap "echo ''; echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM

# Wait for background processes
wait
