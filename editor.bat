@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo No existe el entorno. Ejecuta primero entorno.bat
    if not defined PUERTOBRAVO_SIN_PAUSA pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" editor_mods.py
