CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS warehouse.invoice_line (
    source_row integer PRIMARY KEY CHECK (source_row > 1),
    invoice_no text NOT NULL,
    stock_code text NOT NULL,
    description text,
    quantity integer NOT NULL,
    invoice_at timestamp NOT NULL,
    unit_price numeric(18, 6) NOT NULL,
    customer_id text,
    country text NOT NULL,
    line_kind text NOT NULL CHECK (line_kind IN ('sale', 'return', 'adjustment')),
    line_amount numeric(23, 6) GENERATED ALWAYS AS (quantity * unit_price) STORED
);

CREATE INDEX IF NOT EXISTS invoice_line_invoice_at_idx ON warehouse.invoice_line (invoice_at);
CREATE INDEX IF NOT EXISTS invoice_line_customer_idx ON warehouse.invoice_line (customer_id)
    WHERE customer_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS warehouse.dataset_load (
    singleton boolean PRIMARY KEY CHECK (singleton),
    source_sha256 text NOT NULL CHECK (length(source_sha256) = 64),
    raw_rows integer NOT NULL,
    duplicate_rows integer NOT NULL,
    loaded_rows integer NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),
    CHECK (raw_rows = duplicate_rows + loaded_rows)
);
