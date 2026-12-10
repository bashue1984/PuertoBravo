@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ============================================================
echo  Puerto Bravo: Ley del Asfalto - Preparar el entorno
echo ============================================================
echo.
echo Este script crea un entorno virtual de Python en la carpeta .venv
echo e instala todo lo necesario para jugar, compilar y probar el juego (requirements-dev.txt).
echo Con PUERTOBRAVO_SIN_PAUSA=1 no espera una tecla al terminar.
echo.

set "PY="
rem El juego se hace con Python 3.15: la misma version en el README, en CONTRIBUTING y en compilar.bat
rem (herramientas\comprobar_entorno.py). La numpy para procesadores antiguos esta hecha para ella.
py -3.15 --version >nul 2>&1 && set "PY=py -3.15"
if not defined PY python -c "import sys; sys.exit(sys.version_info[:2] != (3, 15))" >nul 2>&1 && set "PY=python"
if not defined PY (
    echo ERROR: no se ha encontrado Python 3.15. Instalalo desde python.org
    echo y marca la casilla para anadirlo al PATH.
    if not defined PUERTOBRAVO_SIN_PAUSA pause
    exit /b 1
)
echo Usando:
%PY% --version
echo.

if exist ".venv\Scripts\python.exe" (
    echo El entorno .venv ya existe. Se actualizan las dependencias.
) else (
    echo Creando el entorno virtual...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo ERROR: no se pudo crear el entorno virtual.
        if not defined PUERTOBRAVO_SIN_PAUSA pause
        exit /b 1
    )
)

echo Actualizando pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
echo Instalando dependencias. Puede tardar unos minutos...
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 (
    echo.
    echo ERROR: fallo al instalar las dependencias. Revisa la conexion a Internet.
    if not defined PUERTOBRAVO_SIN_PAUSA pause
    exit /b 1
)

echo.
echo Entorno listo.
echo   - Para jugar:     jugar.bat
echo   - Para compilar:  compilar.bat
echo   - Para probar:    probar.bat
echo.
if not defined PUERTOBRAVO_SIN_PAUSA pause
endlocal
