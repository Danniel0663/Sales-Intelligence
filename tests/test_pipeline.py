"""Exercise ETL labels, multi-day forecasting, and HTTP contract."""
from fastapi.testclient import TestClient
import numpy as np
import pandas as pd
import pytest
from sqlalchemy import create_engine

from api.main import create_app
from models.train import BASELINE, evaluate, forecast_window
from src.etl import transform
from src.explore import EXPECTED_COLUMNS


@pytest.fixture
def rows():
    base = [
        ("100", "001", "Mug", 2, "2011-01-01", 4.25, "17", "France"),
        ("100", "001", "Mug", 2, "2011-01-01", 4.25, "17", "France"),
        ("c101", "001", None, -2, "2011-01-02", 4.25, "17", "France"),
        ("102", "003", None, -1, "2011-01-02", 1.00, None, "France"),
        ("103", "003", None, 1, "2011-01-02", 0.00, None, "France"),
    ]
    frame = pd.DataFrame(base, columns=EXPECTED_COLUMNS)
    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"])
    return frame


def test_transform_keeps_lineage_and_separates_sales_returns_adjustments(rows):
    output = transform(rows)
    assert output["source_row"].tolist() == [2, 4, 5, 6]
    assert output["line_kind"].tolist() == ["sale", "return", "adjustment", "adjustment"]
    assert output["customer_id"].isna().sum() == 2
    assert len(rows) == 5


def test_transform_rejects_missing_required_fields(rows):
    rows.loc[2, "Country"] = None
    with pytest.raises(ValueError, match="required transaction field"):
        transform(rows)


def test_seasonal_forecast_uses_only_origin_history():
    observed = pd.Series([10] * 21 + [1, 2, 3, 4, 5, 6, 7],
                         index=pd.date_range("2020-01-01", periods=28))
    dates = pd.date_range("2020-01-29", periods=7)
    assert forecast_window(None, observed, dates) == [1, 2, 3, 4, 5, 6, 7]


def test_temporal_evaluation_keeps_test_data_after_validation():
    series = pd.Series(np.arange(140) % 7 * 10.0 + 100, index=pd.date_range("2020-01-01", periods=140))
    result = evaluate(series)
    assert result["selected_model"] == BASELINE
    assert result["training_cutoff"] < result["validation_start"]
    assert result["validation_end"] < result["test_start"] <= result["test_end"]
    assert result["test"]["selected"]["mae_gbp"] == 0
    assert result["test"]["selected"]["days"] == 28
    assert result["forecast"][0]["forecast_date"] > result["as_of"]
    assert len(result["forecast"]) == 7


def test_forecast_rejects_missing_calendar_days():
    series = pd.Series(np.ones(140), index=pd.date_range("2020-01-01", periods=140))
    with pytest.raises(ValueError, match="consecutive"):
        evaluate(series.drop(series.index[10]))


def test_api_liveness_and_documentation():
    with TestClient(create_app(create_engine("sqlite://"))) as client:
        assert client.get("/health").json() == {"status": "ok"}
        paths = client.get("/openapi.json").json()["paths"]
        assert {"/v1/sales/summary", "/v1/customers/segments", "/v1/forecast"} <= set(paths)


@pytest.mark.parametrize("url", [
    "/v1/sales/summary?start=2011-02-01&end=2011-01-01",
    "/v1/sales/countries?limit=0",
    "/v1/sales/trend?grain=year",
])
def test_api_rejects_invalid_parameters(url):
    with TestClient(create_app(create_engine("sqlite://"))) as client:
        assert client.get(url).status_code == 422


def test_missing_warehouse_returns_service_unavailable():
    with TestClient(create_app(create_engine("sqlite://"))) as client:
        assert client.get("/ready").status_code == 503
