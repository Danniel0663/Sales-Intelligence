"""Load a validated, deduplicated UCI snapshot into PostgreSQL."""
import argparse
import json
import sys
from tempfile import TemporaryFile
from zipfile import BadZipFile

import pandas as pd
from psycopg2 import Error as PostgresError
from sqlalchemy.exc import SQLAlchemyError

from .database import SQL_DIR, create_database_engine
from .download_data import DATASET_PATH, validate_workbook
from .explore import EXPECTED_SHAPE, read_workbook

REQUIRED_VALUES = ["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice", "Country"]
COLUMN_MAP = {
    "InvoiceNo": "invoice_no", "StockCode": "stock_code", "Description": "description",
    "Quantity": "quantity", "InvoiceDate": "invoice_at", "UnitPrice": "unit_price",
    "CustomerID": "customer_id", "Country": "country",
}
LOAD_COLUMNS = ["source_row", *COLUMN_MAP.values(), "line_kind"]


def transform(frame: pd.DataFrame) -> pd.DataFrame:
    """Preserve all distinct source rows and label sales, returns and adjustments."""
    if frame[REQUIRED_VALUES].isna().any().any():
        raise ValueError("A required transaction field is missing. Warehouse load aborted.")
    classified = frame.drop_duplicates().copy()
    classified["source_row"] = classified.index + 2
    cancelled = classified["InvoiceNo"].str.upper().str.startswith("C")
    sale = ~cancelled & classified["Quantity"].gt(0) & classified["UnitPrice"].gt(0)
    returned = cancelled & classified["Quantity"].lt(0) & classified["UnitPrice"].gt(0)
    classified["line_kind"] = "adjustment"
    classified.loc[sale, "line_kind"] = "sale"
    classified.loc[returned, "line_kind"] = "return"
    return classified.rename(columns=COLUMN_MAP)[LOAD_COLUMNS]


def load_snapshot(engine, data: pd.DataFrame, checksum: str, raw_count: int) -> dict:
    """Serialize loads and atomically replace the active warehouse snapshot."""
    counts = {
        "raw_rows": raw_count,
        "duplicate_rows": raw_count - len(data),
        "loaded_rows": len(data),
        "source_sha256": checksum,
    }
    columns = ", ".join(LOAD_COLUMNS)
    connection = engine.raw_connection()
    try:
        with connection.cursor() as cursor, TemporaryFile(mode="w+", encoding="utf-8", newline="") as csv:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext('sales_intelligence_snapshot'))")
            for filename in ("01_schema.sql", "02_analytics.sql"):
                cursor.execute((SQL_DIR / filename).read_text(encoding="utf-8"))
            cursor.execute("""
                CREATE TEMP TABLE incoming (LIKE warehouse.invoice_line
                    INCLUDING DEFAULTS INCLUDING GENERATED INCLUDING CONSTRAINTS) ON COMMIT DROP
            """)
            data.to_csv(csv, index=False, header=False, date_format="%Y-%m-%d %H:%M:%S")
            csv.seek(0)
            cursor.copy_expert(f"COPY incoming ({columns}) FROM STDIN WITH (FORMAT CSV)", csv)
            cursor.execute("SELECT count(*), count(DISTINCT source_row) FROM incoming")
            if cursor.fetchone() != (len(data), len(data)):
                raise ValueError("Warehouse staging row reconciliation failed.")
            # DELETE and INSERT remain MVCC-safe for readers of the preceding snapshot.
            cursor.execute("DELETE FROM warehouse.invoice_line")
            cursor.execute(f"INSERT INTO warehouse.invoice_line ({columns}) SELECT {columns} FROM incoming")
            cursor.execute("""
                INSERT INTO warehouse.dataset_load (singleton, source_sha256, raw_rows, duplicate_rows, loaded_rows)
                VALUES (true, %(source_sha256)s, %(raw_rows)s, %(duplicate_rows)s, %(loaded_rows)s)
                ON CONFLICT (singleton) DO UPDATE SET source_sha256 = excluded.source_sha256,
                    raw_rows = excluded.raw_rows, duplicate_rows = excluded.duplicate_rows,
                    loaded_rows = excluded.loaded_rows, loaded_at = now()
            """, counts)
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        checksum = validate_workbook(DATASET_PATH)
        frame = read_workbook(DATASET_PATH)
        if frame.shape != EXPECTED_SHAPE:
            raise ValueError(f"Expected official workbook shape {EXPECTED_SHAPE}; got {frame.shape}.")
        snapshot = transform(frame)
        engine = create_database_engine()
        try:
            counts = load_snapshot(engine, snapshot, checksum, len(frame))
        finally:
            engine.dispose()
    except (OSError, ValueError, BadZipFile, PostgresError, SQLAlchemyError) as error:
        print(f"Warehouse load failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(counts, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
