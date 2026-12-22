@echo off
setlocal
title Mi PC en el iPhone
cd /d "%~dp0"
set "VENV=%LOCALAPPDATA%\MiPCenIPhone\python"
set "VPY=%VENV%\Scripts\python.exe"

if exist "%VENV%\listo.txt" (
  fc /b requirements.txt "%VENV%\listo.txt" >nul 2>&1 && goto :arrancar
)

echo.
echo   Preparando todo. Solo pasa la primera vez y tarda un par de minutos.
echo.
call :buscar
if not defined PY (
  echo   Instalando Python...
  winget install -e --id Python.Python.3.13 --scope user --accept-source-agreements --accept-package-agreements
  call :buscar
)
if not defined PY (
  echo.
  echo   No pude instalar Python solo. Descargalo de https://www.python.org/downloads/
  echo   instalalo y vuelve a abrir este archivo.
  echo.
  pause
  exit /b 1
)
if not exist "%VPY%" %PY% -m venv "%VENV%"
if not exist "%VPY%" goto :fallo
"%VPY%" -m pip install --disable-pip-version-check -q -r requirements.txt || goto :fallo
copy /y requirements.txt "%VENV%\listo.txt" >nul

:arrancar
rem pythonw = sin ventana: queda en segundo plano, con su iconito junto al reloj
start "" "%VENV%\Scripts\pythonw.exe" "%~dp0servidor.py" %*
exit /b

:buscar
set "PY="
py -3 -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>&1 && set "PY=py -3" && exit /b
python -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>&1 && set "PY=python" && exit /b
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
exit /b

:fallo
echo.
echo   Algo fallo al preparar. Revisa tu internet y vuelve a abrir este archivo.
pause
exit /b 1
