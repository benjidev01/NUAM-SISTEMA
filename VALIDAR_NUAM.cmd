@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" (
  echo Falta preparar Python. Sigue GUIA_INSTALACION_WINDOWS.txt.
  exit /b 1
)
if not exist "backend\.env" (
  echo Falta backend\.env. Ejecuta setup_local.py y configura PostgreSQL.
  exit /b 1
)
if not exist "frontend\node_modules" (
  echo Falta ejecutar npm.cmd ci desde frontend.
  exit /b 1
)
if exist "%~dp0..\tools\postgresql17\pgsql\bin\libpq.dll" (
  set "PATH=%~dp0..\tools\postgresql17\pgsql\bin;%PATH%"
)
if not exist "validacion" mkdir "validacion"
pushd backend
.venv\Scripts\python.exe manage.py check > "..\validacion\check.log" 2>&1
if errorlevel 1 goto :backend_error
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run > "..\validacion\modelo.log" 2>&1
if errorlevel 1 goto :backend_error
.venv\Scripts\python.exe manage.py migrate --check > "..\validacion\migraciones.log" 2>&1
if errorlevel 1 goto :backend_error
.venv\Scripts\python.exe manage.py test core --verbosity 2 --noinput > "..\validacion\pruebas.log" 2>&1
if errorlevel 1 goto :backend_error
popd
pushd frontend
call npm.cmd run build > "..\validacion\build.log" 2>&1
if errorlevel 1 goto :frontend_error
popd
echo Pruebas, modelo, migraciones y compilacion aprobados. Ver carpeta validacion.
echo El protocolo de rendimiento se ejecuta aparte segun README. No certifica revision de pares.
exit /b 0
:backend_error
popd
echo Fallo la validacion del backend. Revisa validacion antes de demostrar.
exit /b 1
:frontend_error
popd
echo Fallo la compilacion. Revisa validacion\build.log.
exit /b 1
