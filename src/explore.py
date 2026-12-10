"""Profile the original Online Retail workbook and write two local reports."""
import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import pandas as pd
from openpyxl.utils.exceptions import InvalidFileException

from .download_data import DATASET_PATH, PROJECT_ROOT, validate_workbook

EXPECTED_COLUMNS = (
    "InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice",
    "CustomerID", "Country",
)
EXPECTED_SHAPE = (541_909, len(EXPECTED_COLUMNS))
OUTPUT_JSON = PROJECT_ROOT / "data" / "processed" / "profile.json"
OUTPUT_REPORT = PROJECT_ROOT / "reports" / "day_01_profile.md"

METRIC_LABELS = {
    "duplicate_rows": "Filas duplicadas adicionales / Additional duplicate rows",
    "unique_customers": "Clientes identificados / Identified customers",
    "unique_products": "Códigos de producto / Distinct stock codes",
    "unique_countries": "Valores de país / Distinct country labels",
    "unique_invoices": "Facturas distintas / Distinct invoices",
    "cancelled_rows": "Líneas con prefijo C / Rows with C-prefixed invoice",
    "cancelled_invoices": "Facturas distintas con prefijo C / Distinct C-prefixed invoices",
    "negative_quantity_rows": "Líneas con cantidad negativa / Negative quantity rows",
    "negative_price_rows": "Líneas con precio negativo / Negative price rows",
    "zero_price_rows": "Líneas con precio cero / Zero price rows",
}


def validate_columns(frame: pd.DataFrame) -> None:
    actual = tuple(frame.columns)
    if actual != EXPECTED_COLUMNS:
        raise ValueError(f"Unexpected workbook columns. Expected {EXPECTED_COLUMNS}; got {actual}.")


def read_workbook(path: Path) -> pd.DataFrame:
    """Read typed identifiers, numerical fields and timestamps from the first sheet."""
    if not path.is_file():
        raise FileNotFoundError(f"Workbook not found: {path}. Run python -m src.download_data.")
    frame = pd.read_excel(
        path,
        engine="openpyxl",
        dtype={
            "InvoiceNo": "string",
            "StockCode": "string",
            "Description": "string",
            "Quantity": "Int64",
            "UnitPrice": "Float64",
            "CustomerID": "string",
            "Country": "string",
        },
        keep_default_na=False,
        na_values=[""],
    )
    validate_columns(frame)
    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"], errors="raise")
    return frame


def build_profile(frame: pd.DataFrame, path: Path, checksum: str) -> dict:
    """Summarize the data without changing or discarding any rows."""
    validate_columns(frame)
    row_count, column_count = frame.shape
    null_counts = frame.isna().sum()
    cancelled = frame["InvoiceNo"].str.upper().str.startswith("C", na=False)
    dates = frame["InvoiceDate"]
    stats = frame[["Quantity", "UnitPrice"]].describe()
    return {
        "source": {
            "file": path.name,
            "size_bytes": path.stat().st_size,
            "sha256": checksum,
        },
        "shape": {"rows": row_count, "columns": column_count},
        "columns": {
            column: {
                "dtype": str(frame[column].dtype),
                "null_count": int(null_counts[column]),
                "null_pct": round(100 * int(null_counts[column]) / row_count, 4) if row_count else None,
            }
            for column in frame
        },
        "first_rows": json.loads(frame.head().to_json(orient="records", date_format="iso")),
        "metrics": {
            "duplicate_rows": int(frame.duplicated().sum()),
            "unique_customers": frame["CustomerID"].nunique(),
            "unique_products": frame["StockCode"].nunique(),
            "unique_countries": frame["Country"].nunique(),
            "unique_invoices": frame["InvoiceNo"].nunique(),
            "cancelled_rows": int(cancelled.sum()),
            "cancelled_invoices": frame.loc[cancelled, "InvoiceNo"].nunique(),
            "negative_quantity_rows": int(frame["Quantity"].lt(0).sum()),
            "negative_price_rows": int(frame["UnitPrice"].lt(0).sum()),
            "zero_price_rows": int(frame["UnitPrice"].eq(0).sum()),
        },
        "date_range": {
            "min": None if dates.isna().all() else dates.min().isoformat(),
            "max": None if dates.isna().all() else dates.max().isoformat(),
        },
        "descriptive_statistics": json.loads(stats.to_json(double_precision=12)),
        "deep_memory_bytes": int(frame.memory_usage(index=True, deep=True).sum()),
    }


def markdown_table(headers: list[str], rows) -> str:
    def line(values) -> str:
        cells = ("—" if value is None else str(value).replace("|", "&#124;").replace("\n", " ")
                 for value in values)
        return "| " + " | ".join(cells) + " |"

    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)])


def render_report(profile: dict) -> str:
    source = profile["source"]
    dimensions = profile["shape"]
    dates = profile["date_range"]
    columns = profile["columns"]
    stats = profile["descriptive_statistics"]
    return "\n\n".join([
        "# Exploración inicial / Initial data profile",
        f"**Archivo / Workbook** · {source['file']} · {source['size_bytes']:,} bytes · "
        f"SHA-256: `{source['sha256']}`",
        f"**Dimensiones / Dimensions** · {dimensions['rows']:,} filas / rows × "
        f"{dimensions['columns']} columnas / columns. "
        f"Memoria estimada / Estimated memory: {profile['deep_memory_bytes']:,} bytes.",
        f"**Periodo observado / Observed date range** · {dates['min']} — {dates['max']} "
        "(hora del archivo / workbook time).",
        "## Indicadores / Metrics",
        markdown_table(["Indicador / Metric", "Valor / Value"],
                       ((label, f"{profile['metrics'][key]:,}") for key, label in METRIC_LABELS.items())),
        "Una fila es una línea de factura. Los recuentos distintos excluyen valores nulos. "
        "Los duplicados se cuentan desde la segunda ocurrencia de una fila idéntica. "
        "Una cancelación se identifica por el prefijo C de InvoiceNo. Las cantidades negativas "
        "se cuentan por separado. Los importes unitarios están en GBP.",
        "A row is an invoice line. Distinct counts exclude missing values. Duplicates count "
        "repeated identical rows after the first occurrence. An invoice prefix of C flags a "
        "cancellation. Negative quantities are counted separately. Unit prices are in GBP.",
        "## Tipos y valores faltantes / Types and missing values",
        markdown_table(["Columna / Column", "Tipo / Type", "Nulos / Missing", "%"],
                       ((column, item["dtype"], f"{item['null_count']:,}", item["null_pct"])
                        for column, item in columns.items())),
        "## Estadísticas numéricas / Numerical summary",
        markdown_table(["Estadística / Statistic", "Quantity", "UnitPrice (GBP)"],
                       ((stat, stats["Quantity"][stat], stats["UnitPrice"][stat])
                        for stat in stats["Quantity"])),
        "## Primeros registros / First records",
        markdown_table(list(columns), ([row[column] for column in columns] for row in profile["first_rows"])),
        "Fuente / Source · [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online-retail).",
    ]) + "\n"


def write_output(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temporary:
        staged = Path(temporary) / path.name
        staged.write_text(content, encoding="utf-8", newline="\n")
        staged.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        checksum = validate_workbook(DATASET_PATH)
        frame = read_workbook(DATASET_PATH)
        if frame.shape != EXPECTED_SHAPE:
            raise ValueError(f"Expected {EXPECTED_SHAPE} from UCI; found {frame.shape}.")
        profile = build_profile(frame, DATASET_PATH, checksum)
        write_output(OUTPUT_JSON, json.dumps(profile, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        write_output(OUTPUT_REPORT, render_report(profile))
    except (OSError, ValueError, BadZipFile, InvalidFileException, KeyError) as error:
        print(f"Could not profile {DATASET_PATH.name}: {error}", file=sys.stderr)
        return 1
    print(f"Profiled {frame.shape[0]:,} rows and {frame.shape[1]} columns.")
    print(f"JSON: {OUTPUT_JSON}\nReport: {OUTPUT_REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
