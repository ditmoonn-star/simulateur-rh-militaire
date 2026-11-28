@echo off
setlocal
cd /d "%~dp0"
title Simulateur RH - Armee francaise

where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe ou absent du PATH.
    echo Installez Python 3.10 ou superieur depuis https://www.python.org/downloads/
    echo Cochez "Add Python to PATH" pendant l'installation.
    pause
    exit /b 1
)

echo [1/3] Preparation de l'environnement Python...
if not exist "backend\venv" (
    python -m venv "backend\venv"
)
call "backend\venv\Scripts\activate.bat"
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r "backend\requirements.txt"

if not exist "frontend\dist" (
    echo [2/3] Construction de l'interface...
    where npm >nul 2>nul
    if not errorlevel 1 (
        pushd frontend
        call npm install --no-audit --no-fund
        call npm run build
        popd
    ) else (
        echo [ATTENTION] npm introuvable et frontend\dist absent : l'interface ne sera pas disponible.
    )
) else (
    echo [2/3] Interface deja construite.
)

echo [3/3] Demarrage du serveur sur http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000"
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
