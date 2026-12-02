@echo off
echo Starting DermaLens AI Backend (FastAPI on port 8000)...
start "DermaLens Backend" cmd /k "cd /d "%~dp0backend" && uvicorn app.main:app --reload --port 8000"

echo Starting DermaLens AI Frontend (Vite on port 5173)...
start "DermaLens Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo Both services are starting in separate windows.
echo Frontend: http://localhost:5173
echo Backend Docs: http://localhost:8000/docs
