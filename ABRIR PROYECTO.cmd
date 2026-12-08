@echo off
setlocal
set "NUAM_HOME=%~dp0"
cd /d "%NUAM_HOME%"
if exist "%NUAM_HOME%work\inicio_proyecto.py" (
  set "NUAM_INICIO=%NUAM_HOME%work\inicio_proyecto.py"
  set "NUAM_PYTHON=%NUAM_HOME%work\NUAM-SISTEMA\backend\.venv\Scripts\python.exe"
) else if exist "%NUAM_HOME%..\work\inicio_proyecto.py" (
  set "NUAM_INICIO=%NUAM_HOME%..\work\inicio_proyecto.py"
  set "NUAM_PYTHON=%NUAM_HOME%..\work\NUAM-SISTEMA\backend\.venv\Scripts\python.exe"
) else (
  set "NUAM_INICIO=%NUAM_HOME%inicio_proyecto.py"
  set "NUAM_PYTHON=%NUAM_HOME%NUAM-SISTEMA\backend\.venv\Scripts\python.exe"
)
if not exist "%NUAM_PYTHON%" (
  echo Primero instala el proyecto siguiendo la guia Word incluida.
  echo Este acceso usa la instalacion preparada de este computador.
  pause
  exit /b 1
)
echo Iniciando Proyecto NUAM. Espera a que se abra el navegador...
"%NUAM_PYTHON%" "%NUAM_INICIO%" %*
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0
