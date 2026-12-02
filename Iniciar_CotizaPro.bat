@echo off
title Iniciar CotizaPro
cd /d "%~dp0"

docker info >nul 2>&1
if errorlevel 1 (
    echo Abre Docker Desktop antes de iniciar CotizaPro.
    pause
    exit /b 1
)

echo Iniciando CotizaPro...
docker compose up -d

if errorlevel 1 (
    echo Error al iniciar CotizaPro.
    pause
    exit /b 1
)

timeout /t 10 /nobreak >nul
start "" "http://localhost:8080"
exit