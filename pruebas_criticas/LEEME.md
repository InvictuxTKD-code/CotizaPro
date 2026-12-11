# Pruebas críticas complementarias (10-12-2026)

Rama base: `mejoras-finales` (commit 1db67d2).

- `correcciones_y_pruebas.patch`: 2 correcciones (filtros de fecha de cotizaciones y texto con marcado en el PDF) y 22 pruebas nuevas
  (`test_seguridad.py`, `test_cp22_manipulacion.py`). Aplicar desde la raíz del repositorio: `git apply pruebas_criticas/correcciones_y_pruebas.patch`
- `guiones/`: scripts de carga (CP-17), seguridad (CP-18), respaldo (CP-19), aprobaciones simultáneas (CP-20) y tiempo del asistente.
  Requieren PostgreSQL y el backend corriendo en `127.0.0.1:8000`; `seed.py` crea los datos de prueba.
- `salidas/`: salidas de consola citadas en el informe (anexo 2).

Los tiempos se midieron en un servidor de 2 procesadores y 8 GB compartido con el generador de carga: son referenciales.
