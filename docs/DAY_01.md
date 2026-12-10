# Día 1 / Day 1 · Entorno y exploración

**Fecha / Date:** 2026-12-10

## Entorno Windows / Windows environment

| Componente / Component | Verificación / Verification |
| --- | --- |
| Python | Instalado por usuario / Installed for the current user · 3.13.17 x64 |
| Pip | Disponible dentro de `.venv` / Available inside `.venv` · 26.2.2 |
| Git | Disponible en Windows / Available on Windows · 2.56.0.windows.4 |
| Visual Studio Code | Instalado y abierto en Sales-Intelligence / Installed with Sales-Intelligence open · 1.149.0 |
| Docker | Sin instalación detectada / No installation detected · días / days 7–10 |
| PostgreSQL | Sin instalación detectada / No installation detected · día / day 3 |
| Power BI Desktop | Sin instalación detectada / No installation detected · día / day 5 |

## Trabajo realizado

- Creé el repositorio local y el entorno virtual en `Portfolio/Sales-Intelligence`. Instalé las 12 dependencias directas y fijé sus versiones y las transitivas en `requirements.txt`. Ejecuté `setup.ps1` y `pip check` con éxito.
- Descargué el ZIP oficial de UCI y verifiqué el CRC del ZIP y de los componentes del Excel. El archivo original extraído pesa 23.715.344 bytes y su SHA-256 es `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`.
- Verifiqué 541.909 líneas y las ocho columnas esperadas. El perfil registró 135.080 nulos en CustomerID, 1.454 en Description y 5.268 repeticiones exactas adicionales. La ficha de UCI declara ausencia de faltantes. El perfil usa las celdas observadas en el Excel descargado.
- Generé `data/processed/profile.json` y el [reporte bilingüe](../reports/day_01_profile.md). Ejecuté todas las celdas del [notebook](../notebooks/01_initial_eda.ipynb) con nbconvert y guardé sus resultados.
- Ejecuté Pytest con datos sintéticos. Pasaron las 11 pruebas de esquema, lectura, integridad, nulos, duplicados, cancelaciones, estadísticas y manejo de errores.
- Configuré la autoría y el registro del commit con la identidad local del proyecto y la dirección `noreply` de [Danniel0663](https://github.com/Danniel0663). La rama local es `main` y la publicación queda sujeta a autorización.

## Incidencias y pendientes

- El comando `python` apuntaba al alias de Microsoft Store y Pip carecía de un comando disponible. Instalé Python 3.13 por usuario y usé su ejecutable para crear `.venv`. VS Code tampoco estaba en la ruta de comandos y quedó instalado por usuario.
- WinGet informó un problema al actualizar su índice durante la instalación de VS Code. Resolví la comprobación verificando el instalador descargado, la versión instalada y la ventana abierta. Durante nbconvert, ZeroMQ informó que usaría un hilo selector adicional en Windows. El notebook terminó y escribió sus salidas.
- Quedan para los días posteriores el ETL y las reglas de limpieza, PostgreSQL y SQL, la segmentación RFM, Power BI, los modelos predictivos, la API, Docker y la preparación para publicar. La fuente no incluye costos de adquisición.

- Normalicé los finales de línea a LF en los archivos de texto del repositorio después de que Git señalara CRLF en la primera revisión del commit.

## Work completed

- Created the local repository and a Python virtual environment under `Portfolio/Sales-Intelligence`. Installed all 12 direct requirements plus their pinned dependencies, then verified `setup.ps1` and `pip check`.
- Downloaded the official UCI ZIP, tested ZIP and XLSX member CRCs, and recorded the SHA-256 of the 23,715,344-byte original workbook.
- Validated 541,909 invoice lines and eight expected columns. The workbook contains 135,080 missing customer IDs, 1,454 missing descriptions, and 5,268 duplicate rows after the first occurrence. The UCI catalog reports no missing values. The profile uses the cells observed in the workbook.
- Produced the local JSON profile and bilingual Markdown report, executed the notebook with nbconvert, and passed all 11 synthetic-fixture tests.
- Set the project Git identity on the local `main` branch using the GitHub account's `noreply` address. Publishing remains pending authorization.

## Issues and remaining work

- The initial Python command was a Microsoft Store alias. A per-user Python installation supplied the interpreter and Pip. VS Code was also installed for the current user and opened in the project folder.
- WinGet reported an index refresh issue during the VS Code installation. The verified installer completed and the project opened successfully. ZeroMQ used a selector thread on Windows during notebook execution, which completed with outputs.
- Normalized the repository text files to LF after the initial staged whitespace check flagged Windows line endings.
- Future stages cover ETL, PostgreSQL/SQL, RFM segmentation, Power BI, predictive modeling, the API, Docker, and GitHub preparation. Acquisition costs are unavailable in the source.

Fuente / Source · [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online-retail).
