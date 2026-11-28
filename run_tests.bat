@echo off
setlocal
cd /d "%~dp0backend"
if not exist "venv" (
    echo Creez d'abord l'environnement avec start_windows.bat
    pause
    exit /b 1
)
call "venv\Scripts\activate.bat"
python -m pytest tests -q
pause
