# Verificación / Verification

2026-12-10 · Windows 11 x64 · Python 3.13.17 · PostgreSQL 17.12

| Componente / Component | Resultado observado / Observed result |
| --- | --- |
| Fuente UCI / UCI source | 541.909 líneas, ocho columnas, SHA-256 `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d` |
| ETL | Dos cargas completas de la misma fuente reconciliaron 536.641 líneas y 5.268 duplicados exactos adicionales / Two full runs reconciled 536,641 rows and 5,268 exact duplicates |
| PostgreSQL | Totales y series diarias y mensuales conciliados / Reconciled aggregate, daily and monthly totals |
| RFM | 4.338 clientes, seis segmentos y 65,58% de repetición / 4,338 customers, six segments and 65.58% repeat rate |
| Pronóstico / Forecast | Dos ejecuciones produjeron el mismo JSON de evaluación y siete fechas / Two runs reproduced the same evaluation JSON and all seven forecast dates |
| API | Servidor Uvicorn consultado por HTTP con PostgreSQL real / Live Uvicorn HTTP requests against the real PostgreSQL database |
| Pytest | 24 pruebas pasaron, incluidas tres de integración con la fuente oficial / All 24 tests passed, including three integration tests against the official source |
| Power BI Desktop 2.160.1233.0 | PBIP abierto y actualizado. Tres páginas revisadas con los indicadores, segmentos y resultados de prueba del modelo / PBIP opened and refreshed. All three pages showed sales, segments and model evaluation |
| Docker Desktop y Compose | Docker Desktop 4.102.0, motor Linux 29.10.1 y Compose v5.8.1. Las imágenes se construyeron, el servicio bootstrap terminó con código 0 y PostgreSQL y la API quedaron saludables. Las 24 pruebas pasaron contra PostgreSQL en Docker. / The full Compose stack bootstrapped successfully, both services passed their health checks, and all 24 tests passed against containerized PostgreSQL. |
| GitHub Actions | Workflow incluido para pruebas y arranque completo en Docker. Se ejecutará al publicar la rama o mediante despacho manual. |

## Incidencias resueltas / Resolved issues

- El instalador clásico de Power BI Desktop informó éxito pero la aplicación solo apareció registrada después de instalarla desde Microsoft Store. Power BI abrió el PBIP una vez corregida la ruta oficial del esquema de metadatos Git.
- Windows Application Control bloqueó extensiones de las ruedas iniciales de SQLAlchemy y Scikit-learn. SQLAlchemy se instaló desde código fuente en modo Python puro; se fijó Scikit-learn 1.7.2, cuya rueda ejecutó el entrenamiento. La configuración de seguridad de Windows se conservó.
- Docker Desktop arrancó con WSL 2 tras el reinicio de Windows. El puerto 55432 estaba en un rango reservado de Windows y bloqueaba el arranque de PostgreSQL. El puerto del anfitrión pasó a 15432. La API conserva el puerto 8000. Los siete valores del pronóstico servidos por HTTP coincidieron con el informe local.
- Power BI Desktop required the Microsoft Store installation and the correct metadata schema location. Windows Application Control required a pure-Python SQLAlchemy build and a compatible Scikit-learn wheel. After reboot, Docker Desktop started on WSL 2. Moving the PostgreSQL host port to 15432 resolved the Windows port reservation. The deployed API returned the same seven forecast values as the checked-in report.

Reproducción / Reproduction · [Pasos de ejecución](../README.md#ejecución-local--local-setup) · [Caso de portafolio / Case study](CASE_STUDY.md) · [Métricas del modelo / Model metrics](../reports/forecast_metrics.json).
