@echo off
title Detener CotizaPro
cd /d "%~dp0"

echo Deteniendo CotizaPro...
docker compose down

if errorlevel 1 (
    echo Error al detener CotizaPro.
    pause
    exit /b 1
)

echo CotizaPro detenido correctamente.
echo Los datos se mantienen guardados.
pause