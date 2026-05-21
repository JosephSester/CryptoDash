#!/bin/bash
# CryptoDash — Start backend (8001) and frontend (3001)

echo "Starting CryptoDash..."

# Backend
cd "$(dirname "$0")/backend"
python -m uvicorn main:app --host 0.0.0.0 --port 8001 --reload &
BACKEND_PID=$!
echo "Backend started on :8001 (PID $BACKEND_PID)"

# Frontend
cd "$(dirname "$0")/frontend"
npx next dev -p 3001 &
FRONTEND_PID=$!
echo "Frontend started on :3001 (PID $FRONTEND_PID)"

echo ""
echo "CryptoDash running:"
echo "  Dashboard: http://localhost:3001"
echo "  API:       http://localhost:8001/docs"
echo ""
echo "Press Ctrl+C to stop both"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
