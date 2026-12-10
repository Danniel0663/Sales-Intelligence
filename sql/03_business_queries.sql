-- Reconcile the original dataset, retained rows, and reporting classification.
SELECT load.raw_rows, load.duplicate_rows, load.loaded_rows, observed.rows_in_warehouse,
       observed.sales, observed.returns, observed.adjustments
FROM warehouse.dataset_load AS load
CROSS JOIN (
    SELECT count(*) AS rows_in_warehouse,
           count(*) FILTER (WHERE line_kind = 'sale') AS sales,
           count(*) FILTER (WHERE line_kind = 'return') AS returns,
           count(*) FILTER (WHERE line_kind = 'adjustment') AS adjustments
    FROM warehouse.invoice_line
) AS observed;

-- Leading markets by net sales. Includes anonymous customer lines.
SELECT country, sum(gross_sales_gbp) AS gross_gbp, sum(returns_gbp) AS returns_gbp,
       sum(net_sales_gbp) AS net_gbp
FROM analytics.daily_country
GROUP BY country ORDER BY net_gbp DESC, country LIMIT 10;

-- Historic monthly trend. Boundary months contain partial coverage.
SELECT date_trunc('month', sale_date)::date AS month, sum(net_sales_gbp) AS net_gbp
FROM analytics.daily_sales
GROUP BY month ORDER BY month;

-- RFM summary and identified customer repeat rate.
SELECT * FROM analytics.segment_summary ORDER BY customers DESC, segment;
SELECT count(*) FILTER (WHERE frequency >= 2) AS repeat_customers,
       count(*) AS eligible_customers,
       round(100.0 * count(*) FILTER (WHERE frequency >= 2) / nullif(count(*), 0), 2) AS repeat_pct
FROM analytics.customer_rfm;
