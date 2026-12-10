"""Select and evaluate a seven-day revenue forecast using temporal backtests."""
import json
from datetime import timedelta

import numpy as np
import pandas as pd
from sqlalchemy import text
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from src.database import PROJECT_ROOT, SQL_DIR, create_database_engine
from src.explore import write_output

HORIZON = 7
EVALUATION_DAYS = 28
MIN_HISTORY = 28
BASELINE = "seasonal_naive_7d"
MODEL_REPORT = PROJECT_ROOT / "reports" / "forecast_metrics.json"


def feature_vector(day, history) -> list[float]:
    """Construct features using only observations preceding the target date."""
    angle = 2 * np.pi * day.day_of_week / 7
    return [
        np.sin(angle), np.cos(angle), float(day.day), float(day.month),
        history[-1], history[-7], history[-14], history[-28],
        np.mean(history[-7:]), np.mean(history[-28:]),
    ]


def fit_candidate(name: str, series: pd.Series):
    if name == BASELINE:
        return None
    if name == "ridge":
        estimator = make_pipeline(StandardScaler(), Ridge(alpha=30.0))
    else:
        estimator = HistGradientBoostingRegressor(
            max_iter=90, learning_rate=0.06, max_leaf_nodes=12,
            min_samples_leaf=12, random_state=42,
        )
    features = [
        feature_vector(series.index[position], series.iloc[:position].to_numpy())
        for position in range(MIN_HISTORY, len(series))
    ]
    return estimator.fit(features, series.iloc[MIN_HISTORY:].to_numpy())


def forecast_window(estimator, observed: pd.Series, dates) -> list[float]:
    history = observed.to_list()
    result = []
    for day in dates:
        if estimator is None:
            prediction = float(history[-7])
        else:
            prediction = float(estimator.predict([feature_vector(day, history)])[0])
        history.append(prediction)
        result.append(prediction)
    return result


def backtest(estimator, series: pd.Series, start: int, end: int) -> dict:
    predictions = []
    for origin in range(start, end, HORIZON):
        dates = series.index[origin:min(end, origin + HORIZON)]
        predictions.extend(forecast_window(estimator, series.iloc[:origin], dates))
    actual = series.iloc[start:end].to_numpy()
    errors = actual - np.asarray(predictions)
    scale = np.abs(actual).sum()
    return {
        "mae_gbp": round(float(np.abs(errors).mean()), 2),
        "rmse_gbp": round(float(np.sqrt(np.mean(errors ** 2))), 2),
        "wape_pct": round(float(100 * np.abs(errors).sum() / scale), 2) if scale else None,
        "days": len(actual),
    }


def evaluate(series: pd.Series) -> dict:
    min_days = MIN_HISTORY * 2 + 2 * EVALUATION_DAYS
    calendar = pd.date_range(series.index.min(), series.index.max(), freq="D")
    if len(series) < min_days or not series.index.equals(calendar) or not np.isfinite(series).all():
        raise ValueError(f"Expected at least {min_days} consecutive finite daily observations.")
    test_start = len(series) - EVALUATION_DAYS
    validation_start = test_start - EVALUATION_DAYS
    candidate_names = (BASELINE, "ridge", "hist_gradient_boosting")
    with threadpool_limits(limits=1):
        validation = {
            name: backtest(fit_candidate(name, series.iloc[:validation_start]), series,
                           validation_start, test_start)
            for name in candidate_names
        }
        selected = min(candidate_names, key=lambda name: validation[name]["mae_gbp"])
        baseline_test = backtest(None, series, test_start, len(series))
        final_test = backtest(fit_candidate(selected, series.iloc[:test_start]), series,
                              test_start, len(series))
        as_of = series.index[-1].date()
        dates = pd.date_range(as_of + timedelta(days=1), periods=HORIZON, freq="D")
        forecast = forecast_window(fit_candidate(selected, series), series, dates)
    return {
        "selected_model": selected,
        "as_of": as_of.isoformat(),
        "training_cutoff": series.index[validation_start - 1].date().isoformat(),
        "validation_start": series.index[validation_start].date().isoformat(),
        "validation_end": series.index[test_start - 1].date().isoformat(),
        "test_start": series.index[test_start].date().isoformat(),
        "test_end": as_of.isoformat(),
        "history_days": len(series),
        "horizon_days": HORIZON,
        "validation": validation,
        "test": {"selected": final_test, "baseline": baseline_test},
        "forecast": [{"forecast_date": day.date().isoformat(), "net_sales_gbp": round(value, 2)}
                     for day, value in zip(dates, forecast, strict=True)],
    }


def main():
    engine = create_database_engine()
    try:
        with engine.connect().execution_options(isolation_level="REPEATABLE READ") as connection:
            checksum = connection.execute(text("SELECT source_sha256 FROM warehouse.dataset_load")).scalar_one()
            daily = pd.read_sql(
                "SELECT sale_date, net_sales_gbp FROM analytics.daily_sales ORDER BY sale_date",
                connection, parse_dates=["sale_date"],
            )
        # Exclude the first and last observed days because the file starts and ends mid-day.
        series = daily.set_index("sale_date")["net_sales_gbp"].astype(float).iloc[1:-1]
        result = evaluate(series)
        result["source_sha256"] = checksum

        with engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(hashtext('sales_intelligence_snapshot'))"))
            current = connection.execute(text("SELECT source_sha256 FROM warehouse.dataset_load")).scalar_one()
            if current != checksum:
                raise ValueError("Warehouse source changed during training. Retry with the new snapshot.")
            connection.exec_driver_sql((SQL_DIR / "04_forecast.sql").read_text(encoding="utf-8"))
            connection.execute(text("DELETE FROM analytics.forecast_daily"))
            connection.execute(text("DELETE FROM analytics.forecast_run"))
            connection.execute(text("""
                INSERT INTO analytics.forecast_run VALUES
                (true, :source_sha256, :selected_model, :as_of,
                    CAST(:validation AS jsonb), CAST(:test AS jsonb))
            """), {**result, "validation": json.dumps(result["validation"]), "test": json.dumps(result["test"])})
            connection.execute(text("""
                INSERT INTO analytics.forecast_daily (forecast_date, net_sales_gbp)
                VALUES (:forecast_date, :net_sales_gbp)
            """), result["forecast"])
        write_output(MODEL_REPORT, json.dumps(result, indent=2, allow_nan=False) + "\n")
        print(f"Model: {result['selected_model']}. Test: {result['test']}. Report: {MODEL_REPORT}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
