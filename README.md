# Sales Intelligence

**Danniel** · [Danniel0663](https://github.com/Danniel0663)

Pipeline de inteligencia comercial con datos reales de comercio electrónico. Carga y audita líneas de factura, calcula ventas y devoluciones, segmenta clientes con RFM y evalúa un pronóstico de ventas netas de siete días. Los resultados se consultan en Power BI y en una API REST de solo lectura.

Commercial analytics pipeline built on real e-commerce data. It audits and loads invoice lines, computes sales and returns, segments customers using RFM, and evaluates a seven-day net-revenue forecast. Results are available in Power BI and through a read-only REST API.

**[Abrir demo pública](https://danniel0663.github.io/Sales-Intelligence/)** · Sin registro

En el navegador puedes filtrar ventas por país, consultar la segmentación RFM, comparar el pronóstico de siete días con su evaluación histórica y descargar los resultados en CSV. Para ejecutar la carga de facturas, recalcular el pronóstico o consultar la API, sigue las instrucciones de ejecución del repositorio. La vista web usa los mismos agregados que el informe Power BI.

![Pulso de ventas con la serie mensual y el desglose por país](docs/dashboard.png)

[Vista del pronóstico en Power BI](docs/pronostico.png) · [Referencia de análisis minorista de Microsoft](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-retail-analysis)

[Informe Power BI](dashboard/Sales%20Intelligence.pbip) · [Caso de portafolio / Case study](docs/CASE_STUDY.md) · [Exploración / EDA](notebooks/01_initial_eda.ipynb) · [Evaluación del modelo / Model evaluation](reports/forecast_metrics.json)

## Resultados verificados / Verified results

| Indicador / Metric | Resultado / Result |
| --- | ---: |
| Líneas fuente / Source lines | 541,909 |
| Duplicados exactos adicionales / Additional exact duplicates | 5,268 |
| Líneas en PostgreSQL / Warehouse lines | 536,641 |
| Ventas brutas / Gross sales | £10,642,110.80 |
| Devoluciones registradas / Recorded returns | £893,979.73 |
| Ventas netas / Net sales | **£9,748,131.07** |
| Clientes elegibles para RFM / Customers eligible for RFM | 4,338 |
| Clientes elegibles con dos o más facturas / Eligible customers with at least two invoices | 65.58% |
| MAE de prueba, modelo de validación / Holdout MAE, validation winner | £11,054.34 |
| MAE de prueba, referencia semanal / Holdout MAE, weekly baseline | £10,835.37 |

HistGradientBoosting ganó en validación. La referencia semanal obtuvo el menor error en la prueba temporal de 28 días. La API y el informe muestran la evaluación junto con el pronóstico histórico del modelo seleccionado en validación.

HistGradientBoosting won during validation. The weekly baseline had lower error on the 28-day holdout. The API and report show the benchmark alongside the historical forecast from the validation winner.

## Arquitectura / Architecture

```mermaid
flowchart LR
    UCI[UCI Online Retail] --> Excel[Original XLSX]
    Excel --> EDA[Profile and EDA]
    Excel --> ETL[Python ETL]
    ETL --> PG[(PostgreSQL warehouse)]
    PG --> SQL[Sales and RFM SQL views]
    SQL --> REST[FastAPI]
    SQL --> ML[Temporal backtest]
    ML --> PG
    SQL --> PBI[Power BI snapshot]
    ML --> PBI
```

| Ruta / Path | Contenido / Contents |
| --- | --- |
| `src/`, `sql/` | Descarga, ETL, almacén y vistas / Download, ETL, warehouse and views |
| `models/`, `reports/` | Entrenamiento y métricas verificadas / Training and measured results |
| `api/` | API de agregados y pronóstico / Aggregate and forecast API |
| `dashboard/` | Informe Power BI, DAX, Power Query y generador / Report, DAX, Power Query and generator |
| `notebooks/`, `docs/` | Análisis exploratorio y metodología / Initial analysis and methodology |
| `tests/`, `.github/workflows/` | Pruebas, integración con PostgreSQL y CI / Tests, PostgreSQL integration and CI |

## Ejecución local / Local setup

**Windows nativo / Native Windows.** Requiere Python 3.13 x64 y PostgreSQL 17. El repositorio ofrece un script para iniciar un clúster exclusivo del proyecto, enlazado a `127.0.0.1`. Instala PostgreSQL con el proveedor oficial o extrae los binarios de EDB y pasa su carpeta `bin` al script si están en una ubicación distinta de la predeterminada. [Binarios de PostgreSQL para Windows](https://www.postgresql.org/download/windows/).

This path requires Python 3.13 x64 and PostgreSQL 17. The script starts a project-specific cluster on localhost. Pass `-PostgresBin` when using a PostgreSQL binary directory other than the default.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File ./setup.ps1
pwsh -NoProfile -ExecutionPolicy Bypass -File ./scripts/start-local-db.ps1
.\.venv\Scripts\python.exe -m src.download_data
.\.venv\Scripts\python.exe -m src.explore
.\.venv\Scripts\python.exe -m src.etl
.\.venv\Scripts\python.exe -m models.train
pwsh -NoProfile -ExecutionPolicy Bypass -File ./scripts/run-local.ps1
```

**Docker Compose.** Crea `.env` desde `.env.example` si todavía no existe y define `POSTGRES_PASSWORD`. El servicio bootstrap descarga UCI, carga PostgreSQL y entrena el modelo antes de iniciar la API. Para alternar con la instalación nativa, libera los puertos locales 15432 y 8000 o configura otros puertos.

Create `.env` from `.env.example` if needed and set `POSTGRES_PASSWORD`. Bootstrap downloads UCI, loads PostgreSQL, and trains the model before the API starts. The native and Compose stacks share host ports 15432 and 8000 by default.

```powershell
docker compose up --build --wait --wait-timeout 540
Invoke-RestMethod http://127.0.0.1:8000/ready
docker compose down
```

**Power BI.** Abre el proyecto PBIP, pulsa **Actualizar** para cargar la instantánea incluida la primera vez y revisa las páginas Ventas, Clientes RFM y Pronóstico. Los datos agregados están embebidos en Power Query. Para recrear la instantánea desde PostgreSQL, cierra el archivo y ejecuta `python -m dashboard.build` usando `.venv).

Open the PBIP project and select **Refresh** on first use. The aggregate snapshot is embedded in Power Query. Close the report and run `python -m dashboard.build` with the project environment to regenerate it from PostgreSQL.

**Pruebas / Tests.** `python -m pytest -q` ejecuta las pruebas unitarias. Con la base ya cargada añade la variable de entorno `SI_INTEGRATION=1` para incluir las comprobaciones del pipeline y de la API con datos reales. Usa el intérprete del entorno virtual.

Run `python -m pytest -q` in the virtual environment. Set `SI_INTEGRATION=1` against a seeded database to include the real-data integration checks.

## API local / Local API

[Swagger UI](http://127.0.0.1:8000/docs) · [OpenAPI](http://127.0.0.1:8000/openapi.json)

| Recurso / Resource | Endpoint |
| --- | --- |
| Estado y datos disponibles / Liveness and readiness | `/health`, `/ready` |
| Resumen, tendencia y mercados / Summary, trend and markets | `/v1/sales/summary`, `/v1/sales/trend`, `/v1/sales/countries` |
| Segmentos y pronóstico / Segments and forecast | `/v1/customers/segments`, `/v1/forecast` |

Los endpoints de ventas aceptan `start` y `end` inclusivos en formato ISO. La tendencia admite `grain=day` o `month`; países admite `limit`. La API devuelve importes como cadenas decimales en GBP.

Sales endpoints accept inclusive ISO dates in `start` and `end`. Trend supports `grain=day` or `month`, and the countries endpoint supports `limit`. Currency amounts are encoded as decimal strings in GBP.

## Fuente, metodología y alcance / Source, method and scope

Daqing Chen (2015), *Online Retail*. Líneas de factura de un minorista británico entre diciembre de 2010 y diciembre de 2011. La fuente carece de costos de adquisición. El proyecto mide ventas y devoluciones en GBP y documenta las reglas de clasificación y los límites del pronóstico. [UCI · CC BY 4.0](https://archive.ics.uci.edu/dataset/352/online-retail) · [DOI](https://doi.org/10.24432/C5BW33).

Daqing Chen (2015), *Online Retail*. UK retailer invoice lines from December 2010 to December 2011. Acquisition costs are unavailable. The project measures gross sales, returns, and net sales in GBP. [UCI · CC BY 4.0](https://archive.ics.uci.edu/dataset/352/online-retail).

[Metodología y caso de portafolio / Methods and case study](docs/CASE_STUDY.md) · [Registro de verificación / Verification log](docs/VERIFICATION.md) · [Registro del Día 1 / Day 1 log](docs/DAY_01.md).
