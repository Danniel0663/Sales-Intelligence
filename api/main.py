"""Serve audited sales aggregates, segments and the published forecast."""
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database import create_database_engine


class Sales(BaseModel):
    gross_sales_gbp: Decimal
    returns_gbp: Decimal
    net_sales_gbp: Decimal


class Summary(Sales):
    sale_lines: int
    return_lines: int
    adjustment_lines: int


class SalesPoint(Sales):
    period: date


class CountrySales(Sales):
    country: str


class Segment(BaseModel):
    segment: str
    customers: int
    avg_recency_days: Decimal
    avg_orders: Decimal
    net_sales_gbp: Decimal


class ForecastPoint(BaseModel):
    forecast_date: date
    net_sales_gbp: Decimal


class Forecast(BaseModel):
    model_name: str
    as_of: date
    source_sha256: str
    test_metrics: dict
    points: list[ForecastPoint]


def get_engine(request: Request):
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Warehouse connection is not configured.")
    return engine


def query(request: Request, statement: str, **parameters) -> list[dict]:
    try:
        with get_engine(request).connect() as connection:
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            connection.exec_driver_sql("SET LOCAL statement_timeout = '5s'")
            rows = connection.execute(text(statement), parameters).mappings()
            return [dict(row) for row in rows]
    except SQLAlchemyError as error:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable.") from error


def interval(start: date | None = None, end: date | None = None) -> dict:
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="start must be on or before end.")
    return {"start": start, "end": end}


DateInterval = Annotated[dict, Depends(interval)]
SALES_AGGREGATES = """
    coalesce(sum(gross_sales_gbp), 0) AS gross_sales_gbp,
    coalesce(sum(returns_gbp), 0) AS returns_gbp,
    coalesce(sum(net_sales_gbp), 0) AS net_sales_gbp
"""
DATE_FILTER = """
    (CAST(:start AS date) IS NULL OR sale_date >= :start)
    AND (CAST(:end AS date) IS NULL OR sale_date <= :end)
"""


def create_app(engine=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = engine
        if engine is None:
            try:
                app.state.engine = create_database_engine()
            except ValueError:
                app.state.engine = None
        yield
        if engine is None and app.state.engine is not None:
            app.state.engine.dispose()

    app = FastAPI(
        title="Sales Intelligence", version="1.0.0", lifespan=lifespan,
        description="Read-only commercial analytics for UCI Online Retail. Monetary values are GBP.",
    )

    @app.get("/health", tags=["Status"])
    def health():
        return {"status": "ok"}

    @app.get("/ready", tags=["Status"])
    def readiness(request: Request):
        if not query(request, "SELECT loaded_rows FROM warehouse.dataset_load WHERE loaded_rows > 0"):
            raise HTTPException(status_code=503, detail="Warehouse has no loaded snapshot.")
        return {"status": "ready"}

    @app.get("/v1/sales/summary", response_model=Summary, tags=["Sales"])
    def summary(request: Request, bounds: DateInterval):
        return query(request, f"""
            SELECT {SALES_AGGREGATES},
                coalesce(sum(sale_lines), 0) AS sale_lines,
                coalesce(sum(return_lines), 0) AS return_lines,
                coalesce(sum(adjustment_lines), 0) AS adjustment_lines
            FROM analytics.daily_country WHERE {DATE_FILTER}
        """, **bounds)[0]

    @app.get("/v1/sales/trend", response_model=list[SalesPoint], tags=["Sales"])
    def sales_trend(request: Request, bounds: DateInterval, grain: Literal["day", "month"] = "month"):
        return query(request, f"""
            SELECT date_trunc(:grain, sale_date::timestamp)::date AS period, {SALES_AGGREGATES}
            FROM analytics.daily_sales WHERE {DATE_FILTER}
            GROUP BY period ORDER BY period
        """, grain=grain, **bounds)

    @app.get("/v1/sales/countries", response_model=list[CountrySales], tags=["Sales"])
    def countries(request: Request, bounds: DateInterval, limit: Annotated[int, Query(ge=1, le=100)] = 10):
        return query(request, f"""
            SELECT country, {SALES_AGGREGATES}
            FROM analytics.daily_country WHERE {DATE_FILTER}
            GROUP BY country ORDER BY net_sales_gbp DESC, country LIMIT :limit
        """, limit=limit, **bounds)

    @app.get("/v1/customers/segments", response_model=list[Segment], tags=["Customers"])
    def segments(request: Request):
        return query(request, """
            SELECT * FROM analytics.segment_summary ORDER BY customers DESC, segment
        """)

    @app.get("/v1/forecast", response_model=Forecast, tags=["Forecast"])
    def forecast(request: Request):
        rows = query(request, """
            SELECT run.model_name, run.as_of, run.source_sha256, run.test_metrics,
                   daily.forecast_date, daily.net_sales_gbp
            FROM analytics.forecast_run AS run
            JOIN warehouse.dataset_load AS load USING (source_sha256)
            CROSS JOIN analytics.forecast_daily AS daily
            ORDER BY daily.forecast_date
        """)
        if not rows:
            raise HTTPException(status_code=503, detail="Forecast has not been published for this snapshot.")
        metadata = {key: rows[0][key] for key in ("model_name", "as_of", "source_sha256", "test_metrics")}
        return {**metadata, "points": rows}

    return app


app = create_app()
