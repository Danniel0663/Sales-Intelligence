CREATE TABLE IF NOT EXISTS analytics.forecast_run (
    singleton boolean PRIMARY KEY CHECK (singleton),
    source_sha256 text NOT NULL,
    model_name text NOT NULL,
    as_of date NOT NULL,
    validation_metrics jsonb NOT NULL,
    test_metrics jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.forecast_daily (
    forecast_date date PRIMARY KEY,
    net_sales_gbp numeric(23, 2) NOT NULL
);
