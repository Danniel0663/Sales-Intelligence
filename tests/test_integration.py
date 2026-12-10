"""Integration checks for the real UCI snapshot loaded in PostgreSQL."""
from decimal import Decimal
import os

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from api.main import create_app
from src.database import create_database_engine

pytestmark = pytest.mark.skipif(os.environ.get("SI_INTEGRATION") != "1", reason="Requires seeded PostgreSQL")


@pytest.fixture(scope="module")
def engine():
    connection_engine = create_database_engine()
    yield connection_engine
    connection_engine.dispose()


@pytest.fixture(scope="module")
def api(engine):
    with TestClient(create_app(engine)) as client:
        yield client


def test_warehouse_reconciles_with_real_workbook(engine):
    with engine.connect() as connection:
        raw, duplicates, loaded = connection.execute(text("""
            SELECT raw_rows, duplicate_rows, loaded_rows FROM warehouse.dataset_load
        """)).one()
        rows, distinct_rows = connection.execute(text("""
            SELECT count(*), count(DISTINCT source_row) FROM warehouse.invoice_line
        """)).one()
    assert (raw, duplicates, loaded) == (541_909, 5_268, 536_641)
    assert rows == distinct_rows == loaded


def test_api_amounts_reconcile_across_endpoints(api):
    assert api.get("/ready").status_code == 200
    summary = api.get("/v1/sales/summary").json()
    assert Decimal(summary["gross_sales_gbp"]) - Decimal(summary["returns_gbp"]) == Decimal(summary["net_sales_gbp"])
    assert sum(summary[name] for name in ("sale_lines", "return_lines", "adjustment_lines")) == 536_641
    months = api.get("/v1/sales/trend").json()
    assert len(months) == 13
    assert sum(Decimal(row["net_sales_gbp"]) for row in months) == Decimal(summary["net_sales_gbp"])
    top = api.get("/v1/sales/countries?limit=1").json()
    assert [row["country"] for row in top] == ["United Kingdom"]


def test_api_forecast_and_rfm_serve_the_current_snapshot(api, engine):
    with engine.connect() as connection:
        total = connection.execute(text("SELECT count(*) FROM analytics.customer_rfm")).scalar_one()
        sha = connection.execute(text("SELECT source_sha256 FROM warehouse.dataset_load")).scalar_one()
    segments = api.get("/v1/customers/segments").json()
    assert sum(segment["customers"] for segment in segments) == total > 4000
    forecast_response = api.get("/v1/forecast")
    assert forecast_response.status_code == 200
    forecast = forecast_response.json()
    assert forecast["source_sha256"] == sha
    assert len(forecast["points"]) == 7
    assert forecast["points"][0]["forecast_date"] > forecast["as_of"]
