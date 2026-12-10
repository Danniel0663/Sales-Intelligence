# Sales Intelligence

**Autor / Author:** Danniel

## Español

Sales Intelligence es un proyecto de inteligencia comercial para analizar ventas y comportamiento de clientes de un comercio electrónico. Sus objetivos son construir indicadores trazables, segmentar clientes con RFM y evaluar modelos de pronóstico de ingresos. El Día 1 cubre el aprovisionamiento de datos, el perfil de calidad y la exploración inicial.

### Fuente y alcance

El archivo original es *Online Retail*, de Daqing Chen (2015). Contiene líneas de factura de un minorista británico entre diciembre de 2010 y diciembre de 2011. Los precios unitarios están en libras esterlinas. El archivo carece de costos de adquisición, por lo que la rentabilidad queda fuera del alcance actual. [UCI, ficha y licencia CC BY 4.0](https://archive.ics.uci.edu/dataset/352/online-retail) · [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33).

### Arquitectura y tecnologías

UCI ZIP → Excel original validado → perfil de calidad en JSON y Markdown → análisis exploratorio en Jupyter. El Día 1 utiliza Python, Pandas, openpyxl, NumPy, Matplotlib, Seaborn, Jupyter y Pytest. La arquitectura prevista incorpora Python/SQL para ETL, PostgreSQL y SQLAlchemy para almacenamiento, Power BI para visualización, Scikit-learn para modelos y FastAPI/Uvicorn en Docker para servir resultados.

## English

Sales Intelligence is a business intelligence project for analyzing e-commerce sales and customer behavior. It aims to produce traceable metrics, segment customers using RFM, and evaluate revenue forecasts. Day 1 covers data acquisition, quality profiling, and exploratory analysis.

### Data and scope

The original *Online Retail* workbook by Daqing Chen (2015) contains invoice lines from a UK retailer between December 2010 and December 2011. Unit prices are in GBP. Acquisition costs are unavailable, so profitability is outside the current scope. [UCI dataset and CC BY 4.0 license](https://archive.ics.uci.edu/dataset/352/online-retail) · [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33).

### Architecture and technology

UCI ZIP → validated original workbook → JSON and Markdown data profile → Jupyter exploration. Day 1 uses Python, Pandas, openpyxl, NumPy, Matplotlib, Seaborn, Jupyter, and Pytest. The architecture roadmap adds Python/SQL ETL, PostgreSQL and SQLAlchemy for storage, Power BI for reporting, Scikit-learn for modeling, and FastAPI/Uvicorn deployed through Docker.

## Instalación y ejecución / Setup and execution

Desde la raíz en PowerShell, con Python 3.13 x64 y Git disponibles. El entorno virtual se crea en `.venv` y `requirements.txt` fija las versiones directas y transitivas para Windows. `requirements.in` declara las dependencias directas.

Run from the project root in PowerShell with Python 3.13 x64 and Git available. The setup builds `.venv` and installs the Windows dependency lock in `requirements.txt`. Direct requirements are listed in `requirements.in`.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File ./setup.ps1
.\.venv\Scripts\python.exe -m src.download_data
.\.venv\Scripts\python.exe -m src.explore
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m jupyter lab
```

Abre `notebooks/01_initial_eda.ipynb` en JupyterLab y ejecuta todas las celdas. En modo no interactivo usa el siguiente comando.

Open `notebooks/01_initial_eda.ipynb` in JupyterLab and run all cells. Use this command for noninteractive verification.

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=240 notebooks/01_initial_eda.ipynb
```

Si tu instalación de Python está en otra ruta, pasa `-PythonExecutable 'C:/ruta/a/python.exe'` a `setup.ps1`. Pass the same option if Python is installed at a custom path. The execution policy argument applies to this PowerShell process only.

## Estructura / Layout

| Ruta / Path | Función / Purpose |
| --- | --- |
| `.venv/` | Entorno Python local / Local Python environment |
| `data/raw/` | Excel de UCI, fuera de Git / UCI workbook, Git-ignored |
| `data/processed/` | Perfil JSON local, fuera de Git / Local JSON profile, Git-ignored |
| `src/` | Descarga, validación y perfilado / Download, validation, and profiling |
| `notebooks/` | Exploración reproducible / Reproducible analysis |
| `reports/` | Reporte publicado en el repositorio local / Report tracked in the local repository |
| `tests/` | Pruebas unitarias con datos sintéticos / Unit tests with synthetic fixtures |
| `docs/` | Registro de implementación / Implementation log |
| `sql/`, `dashboard/`, `models/`, `api/` | Directorios reservados para el cronograma / Directories reserved for future stages |

## Resultados iniciales / Initial findings

| Indicador / Metric | Valor / Value |
| --- | ---: |
| Filas × columnas / Rows × columns | 541,909 × 8 |
| Clientes identificados / Identified customers | 4,372 |
| Códigos de producto / Distinct stock codes | 4,070 |
| Valores de país / Distinct country labels | 38 |
| Facturas únicas / Distinct invoices | 25,900 |
| Líneas y facturas distintas con prefijo C / C-prefixed lines and distinct invoices | 9,288 / 3,836 |
| Filas duplicadas adicionales / Additional duplicate rows | 5,268 |
| CustomerID faltante / Missing CustomerID | 135,080 (24.9267%) |
| Description faltante / Missing Description | 1,454 (0.2683%) |
| Líneas con cantidad negativa / Negative quantity rows | 10,624 |
| Líneas con precio negativo y precio cero / Negative and zero price rows | 2 / 2,515 |
| Periodo observado / Observed date range | 2010-12-01 → 2011-12-09 |

[Reporte de exploración / Exploration report](reports/day_01_profile.md) · [Notebook](notebooks/01_initial_eda.ipynb) · [Registro del Día 1 / Day 1 log](docs/DAY_01.md).

## Cronograma / Roadmap

| Día / Day | Entregable / Deliverable |
| --- | --- |
| 1 | Entorno, descarga y exploración / Environment, download, and exploration |
| 2 | Limpieza, transformación y ETL / Cleaning, transformation, and ETL |
| 3 | PostgreSQL y consultas SQL / PostgreSQL and SQL queries |
| 4 | Análisis comercial y RFM / Commercial analysis and RFM |
| 5 | Dashboard de Power BI / Power BI dashboard |
| 6 | Entrenamiento y evaluación predictiva / Predictive modeling and evaluation |
| 7–10 | API REST, pruebas, Docker, documentación y preparación de GitHub / REST API, tests, Docker, docs, and GitHub preparation |
