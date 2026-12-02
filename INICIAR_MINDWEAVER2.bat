@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM 1. Si existe el entorno virtual del proyecto, usarlo (sin consola).
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m mindweaver2
    exit /b
)

REM 2. Si no, probar con el Python del sistema y el codigo de src\.
where pythonw >nul 2>&1
if %errorLevel% neq 0 (
    echo No encontre Python. Instalalo desde python.org y despues corre:
    echo   python -m venv .venv
    echo   .venv\Scripts\python -m pip install -e .
    pause
    exit /b 1
)
set "PYTHONPATH=%~dp0src"
start "" pythonw -m mindweaver2
