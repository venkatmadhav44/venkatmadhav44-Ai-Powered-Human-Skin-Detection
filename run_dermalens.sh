#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting DermaLens AI Backend (FastAPI on port 8000)..."
(cd "$SCRIPT_DIR/backend" && uvicorn app.main:app --reload --port 8000) &
BACKEND_PID=$!

echo "Starting DermaLens AI Frontend (Vite on port 5173)..."
(cd "$SCRIPT_DIR/frontend" && npm run dev) &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true" EXIT

echo "Frontend: http://localhost:5173"
echo "Backend Docs: http://localhost:8000/docs"
wait
