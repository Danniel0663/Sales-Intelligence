"""Unit tests use only small synthetic fixtures."""
import json

import pandas as pd
import pytest
from zipfile import BadZipFile

from src.download_data import validate_workbook
from src.explore import EXPECTED_COLUMNS, build_profile, read_workbook, render_report, validate_columns


@pytest.fixture
def transaction_frame():
    rows = [
        ("100001", "001", "MUG", 2, "2011-01-01", 3.5, "12345", "United Kingdom"),
        ("100001", "001", "MUG", 2, "2011-01-01", 3.5, "12345", "United Kingdom"),
        ("c100002", "001", None, -1, "2011-01-02", 0, None, "France"),
        ("c100002", "002", "BAG", -4, "2011-01-02", -1.5, None, "France"),
    ]
    frame = pd.DataFrame(rows, columns=EXPECTED_COLUMNS)
    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"])
    return frame


@pytest.fixture
def workbook(tmp_path, transaction_frame):
    path = tmp_path / "sample.xlsx"
    transaction_frame.to_excel(path, index=False)
    return path


def test_validate_columns_accepts_expected_order(transaction_frame):
    validate_columns(transaction_frame)


@pytest.mark.parametrize("columns", [
    EXPECTED_COLUMNS[:-1],
    EXPECTED_COLUMNS[::-1],
    (*EXPECTED_COLUMNS, "Extra"),
])
def test_validate_columns_rejects_wrong_schema(columns):
    with pytest.raises(ValueError, match="Unexpected workbook columns"):
        validate_columns(pd.DataFrame(columns=columns))


def test_read_workbook_preserves_identifiers_and_dates(workbook):
    frame = read_workbook(workbook)
    assert tuple(frame.columns) == EXPECTED_COLUMNS
    assert len(frame) == 4
    assert frame.loc[0, "StockCode"] == "001"
    assert frame.loc[0, "CustomerID"] == "12345"
    assert frame.loc[0, "InvoiceDate"] == pd.Timestamp("2011-01-01")


def test_missing_workbook_raises_actionable_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="src.download_data"):
        read_workbook(tmp_path / "missing.xlsx")


def test_invalid_workbook_fails_integrity_validation(tmp_path):
    path = tmp_path / "broken.xlsx"
    path.write_bytes(b"Invalid XLSX")
    with pytest.raises(BadZipFile):
        validate_workbook(path)


def test_profile_missing_data_and_serialization(workbook):
    profile = build_profile(read_workbook(workbook), workbook, validate_workbook(workbook))
    assert profile["columns"]["CustomerID"]["null_count"] == 2
    assert profile["columns"]["CustomerID"]["null_pct"] == 50
    assert profile["columns"]["Description"]["null_pct"] == 25
    assert profile["columns"]["InvoiceNo"]["null_count"] == 0
    assert profile["first_rows"][2]["CustomerID"] is None
    assert json.loads(json.dumps(profile, allow_nan=False)) == profile


def test_profile_counts_duplicates_cancellations_and_anomalies(workbook):
    profile = build_profile(read_workbook(workbook), workbook, validate_workbook(workbook))
    assert profile["metrics"] == {
        "duplicate_rows": 1,
        "unique_customers": 1,
        "unique_products": 2,
        "unique_countries": 2,
        "unique_invoices": 2,
        "cancelled_rows": 2,
        "cancelled_invoices": 1,
        "negative_quantity_rows": 2,
        "negative_price_rows": 1,
        "zero_price_rows": 1,
    }


def test_descriptive_statistics_and_report(workbook):
    profile = build_profile(read_workbook(workbook), workbook, validate_workbook(workbook))
    assert profile["shape"] == {"rows": 4, "columns": 8}
    assert profile["source"]["size_bytes"] == workbook.stat().st_size
    assert profile["date_range"] == {"min": "2011-01-01T00:00:00", "max": "2011-01-02T00:00:00"}
    assert profile["descriptive_statistics"]["Quantity"]["mean"] == pytest.approx(-0.25)
    assert profile["descriptive_statistics"]["UnitPrice"]["max"] == 3.5
    assert "Quantity" in render_report(profile)
    assert profile["source"]["sha256"] in render_report(profile)


def test_empty_input_has_no_null_percentage_or_date_span(workbook, transaction_frame):
    profile = build_profile(transaction_frame.iloc[:0], workbook, validate_workbook(workbook))
    assert profile["columns"]["CustomerID"]["null_pct"] is None
    assert profile["date_range"] == {"min": None, "max": None}
    assert profile["descriptive_statistics"]["Quantity"]["mean"] is None
    assert profile["first_rows"] == []
