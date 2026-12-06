@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo No existe el entorno. Ejecuta primero entorno.bat
    if not defined PUERTOBRAVO_SIN_PAUSA pause
    exit /b 1
)
rem probar.bat               toda la batería, repartida entre varios procesos a la vez (herramientas\probar_rapido.py)
rem probar.bat -k taller     lo que se escriba detrás se pasa al lanzador: archivos, -k, -n...
rem Con PUERTOBRAVO_SIN_PAUSA=1 no espera una tecla al terminar (para agentes y CI).
rem probar.bat serie         toda la batería en un solo proceso, con pytest, como antes (tarda mucho más)
if /i "%~1"=="serie" (
    echo Ejecutando las pruebas automaticas en serie, en un solo proceso. Tardan bastante.
    ".venv\Scripts\python.exe" -m pytest pruebas -q
) else (
    echo Ejecutando las pruebas automaticas repartidas entre varios procesos a la vez.
    ".venv\Scripts\python.exe" herramientas\probar_rapido.py %*
)
set RESULTADO=%ERRORLEVEL%
echo.
if not defined PUERTOBRAVO_SIN_PAUSA pause
exit /b %RESULTADO%
