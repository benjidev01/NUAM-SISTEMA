@echo off
setlocal
cd /d "%~dp0"
rem Psycopg elige automaticamente el conector disponible (binario o Python).
rem libpq oficial queda disponible para el respaldo sin forzar la opcion lenta.
if exist "%~dp0..\tools\postgresql17\pgsql\bin\libpq.dll" (
  set "PATH=%~dp0..\tools\postgresql17\pgsql\bin;%PATH%"
)
if not exist "backend\.venv\Scripts\python.exe" (
  echo Primero completa la instalacion de GUIA_INSTALACION_WINDOWS.txt.
  pause
  exit /b 1
)
if not exist "frontend\node_modules" (
  echo Faltan dependencias de React. Ejecuta npm.cmd ci desde frontend.
  pause
  exit /b 1
)
echo PostgreSQL debe estar encendido antes de abrir la aplicacion.
echo Si ya tienes Django y Vite abiertos, usa esas ventanas y no los dupliques.
pause
start "NUAM servidor" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000"
start "NUAM pantallas" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"
echo Abre http://127.0.0.1:5173/ cuando ambas ventanas indiquen que estan listas.
pause
