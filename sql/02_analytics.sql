CREATE OR REPLACE VIEW analytics.daily_country AS
SELECT
    invoice_at::date AS sale_date,
    country,
    count(*) FILTER (WHERE line_kind = 'sale') AS sale_lines,
    count(*) FILTER (WHERE line_kind = 'return') AS return_lines,
    count(*) FILTER (WHERE line_kind = 'adjustment') AS adjustment_lines,
    coalesce(sum(line_amount) FILTER (WHERE line_kind = 'sale'), 0) AS gross_sales_gbp,
    coalesce(-sum(line_amount) FILTER (WHERE line_kind = 'return'), 0) AS returns_gbp,
    coalesce(sum(line_amount) FILTER (WHERE line_kind IN ('sale', 'return')), 0) AS net_sales_gbp
FROM warehouse.invoice_line
GROUP BY invoice_at::date, country;

CREATE OR REPLACE VIEW analytics.daily_sales AS
WITH calendar AS (
    SELECT generate_series(min(sale_date), max(sale_date), interval '1 day')::date AS sale_date
    FROM analytics.daily_country
)
SELECT
    calendar.sale_date,
    coalesce(sum(country.gross_sales_gbp), 0) AS gross_sales_gbp,
    coalesce(sum(country.returns_gbp), 0) AS returns_gbp,
    coalesce(sum(country.net_sales_gbp), 0) AS net_sales_gbp
FROM calendar
LEFT JOIN analytics.daily_country AS country USING (sale_date)
GROUP BY calendar.sale_date;

CREATE OR REPLACE VIEW analytics.customer_rfm AS
WITH anchor AS (
    SELECT max(invoice_at::date) + 1 AS as_of FROM warehouse.invoice_line
), customer_sales AS (
    SELECT
        customer_id,
        max(invoice_at::date) FILTER (WHERE line_kind = 'sale') AS last_sale,
        count(DISTINCT invoice_no) FILTER (WHERE line_kind = 'sale') AS frequency,
        sum(line_amount) FILTER (WHERE line_kind IN ('sale', 'return')) AS monetary_gbp
    FROM warehouse.invoice_line
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
    HAVING count(*) FILTER (WHERE line_kind = 'sale') > 0
), features AS (
    SELECT customer_id, anchor.as_of, anchor.as_of - last_sale AS recency_days, frequency,
           monetary_gbp
    FROM customer_sales CROSS JOIN anchor
), scored AS (
    SELECT *,
        ceil(5 * cume_dist() OVER (ORDER BY recency_days DESC))::int AS recency_score,
        ceil(5 * cume_dist() OVER (ORDER BY frequency))::int AS frequency_score,
        ceil(5 * cume_dist() OVER (ORDER BY monetary_gbp))::int AS monetary_score
    FROM features
)
SELECT *,
    CASE
        WHEN recency_score >= 4 AND frequency_score >= 4 AND monetary_score >= 4 THEN 'Champions'
        WHEN recency_score <= 2 AND frequency_score >= 4 THEN 'At risk'
        WHEN recency_score >= 4 AND frequency = 1 THEN 'Recent first purchase'
        WHEN frequency_score >= 4 THEN 'Repeat customers'
        WHEN recency_score <= 2 THEN 'Inactive'
        ELSE 'Other active customers'
    END AS segment
FROM scored;

CREATE OR REPLACE VIEW analytics.segment_summary AS
SELECT segment, count(*) AS customers, round(avg(recency_days), 1) AS avg_recency_days,
       round(avg(frequency), 2) AS avg_orders, sum(monetary_gbp) AS net_sales_gbp
FROM analytics.customer_rfm GROUP BY segment;
