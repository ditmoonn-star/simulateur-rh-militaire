@echo off
setlocal
cd /d "%~dp0"

where node >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Node.js n'est pas installe ou absent du PATH.
    pause
    exit /b 1
)

echo [1/2] Installation des dependances du frontend...
pushd frontend
call npm install --no-audit --no-fund
popd

echo [2/2] Demarrage :
echo   - Frontend (Vite): http://127.0.0.1:5173
echo   - Backend (API)  : http://127.0.0.1:8000
start "" "http://127.0.0.1:5173"

pushd backend
start "Backend API" cmd /k "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
popd
pushd frontend
call npm run dev
popd
pause
