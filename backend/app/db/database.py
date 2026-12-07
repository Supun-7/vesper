import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

APP_DB_URL = os.getenv("APP_DB_URL", "postgresql+psycopg2://believe:believe@localhost:5434/believe")

engine = create_engine(APP_DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


SCHEMA_SQL = """
-- RAW staging tables (loosely mirror Odoo)
CREATE TABLE IF NOT EXISTS raw_products (
    id SERIAL PRIMARY KEY,
    odoo_id INTEGER,
    raw_json JSONB,
    synced_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw_customers (
    id SERIAL PRIMARY KEY,
    odoo_id INTEGER,
    raw_json JSONB,
    synced_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw_vendors (
    id SERIAL PRIMARY KEY,
    odoo_id INTEGER,
    raw_json JSONB,
    synced_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw_sale_orders (
    id SERIAL PRIMARY KEY,
    odoo_id INTEGER,
    raw_json JSONB,
    synced_at TIMESTAMP DEFAULT now()
);

-- CANONICAL / normalized tables
CREATE TABLE IF NOT EXISTS canonical_products (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT,
    sku TEXT,
    category TEXT,
    unit_price NUMERIC,
    stock_on_hand NUMERIC,
    reorder_level NUMERIC
);

CREATE TABLE IF NOT EXISTS canonical_customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT,
    email TEXT,
    phone TEXT,
    city TEXT
);

CREATE TABLE IF NOT EXISTS canonical_transactions (
    transaction_id INTEGER PRIMARY KEY,
    product_id INTEGER,
    customer_id INTEGER,
    quantity NUMERIC,
    unit_price NUMERIC,
    total_amount NUMERIC,
    transaction_date DATE
);

-- Semantic mapping agent output
CREATE TABLE IF NOT EXISTS field_mappings (
    id SERIAL PRIMARY KEY,
    entity TEXT,
    source_field TEXT,
    canonical_field TEXT,
    confidence NUMERIC,
    method TEXT,
    created_at TIMESTAMP DEFAULT now()
);

-- Sync run logging
CREATE TABLE IF NOT EXISTS sync_log (
    id SERIAL PRIMARY KEY,
    entity TEXT,
    row_count INTEGER,
    status TEXT,
    error TEXT,
    run_at TIMESTAMP DEFAULT now()
);

-- Application users are separate from ERP customers and employees. They only
-- control access to Vesper itself.
CREATE TABLE IF NOT EXISTS app_users (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'admin')),
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- Durable synchronization jobs. The API creates these records and a separate
-- worker will claim and perform them in the next implementation step.
CREATE TABLE IF NOT EXISTS sync_jobs (
    id VARCHAR(36) PRIMARY KEY,
    status TEXT NOT NULL CHECK (status IN ('queued', 'running', 'succeeded', 'failed')),
    requested_by TEXT NOT NULL DEFAULT 'manual',
    progress_current INTEGER NOT NULL DEFAULT 0 CHECK (progress_current >= 0),
    progress_total INTEGER,
    message TEXT,
    error TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP
);

-- Full jobs reconcile the ERP; delta jobs process one incoming ERP change.
ALTER TABLE sync_jobs
    ADD COLUMN IF NOT EXISTS sync_type TEXT NOT NULL DEFAULT 'full'
        CHECK (sync_type IN ('full', 'delta'));
ALTER TABLE sync_jobs
    ADD COLUMN IF NOT EXISTS entity TEXT;
ALTER TABLE sync_jobs
    ADD COLUMN IF NOT EXISTS change_reference JSONB;

-- A data version is assembled privately, then published atomically. Queries
-- continue to use the last published version while a new one is building.
CREATE TABLE IF NOT EXISTS data_versions (
    id SERIAL PRIMARY KEY,
    sync_job_id VARCHAR(36) REFERENCES sync_jobs(id),
    sync_type TEXT NOT NULL CHECK (sync_type IN ('full', 'delta')),
    status TEXT NOT NULL CHECK (status IN ('building', 'published', 'failed')),
    record_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    error TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    published_at TIMESTAMP
);

-- Singleton pointer to the currently safe version used by user queries.
CREATE TABLE IF NOT EXISTS active_data_version (
    singleton BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (singleton),
    version_id INTEGER REFERENCES data_versions(id),
    updated_at TIMESTAMP NOT NULL DEFAULT now()
);

INSERT INTO active_data_version (singleton, version_id)
VALUES (TRUE, NULL)
ON CONFLICT (singleton) DO NOTHING;

-- There may only be one active synchronization job at a time. Completed jobs
-- remain in the table as useful operational history.
CREATE UNIQUE INDEX IF NOT EXISTS one_active_sync_job
    ON sync_jobs ((1))
    WHERE status IN ('queued', 'running');

CREATE INDEX IF NOT EXISTS sync_jobs_created_at_idx
    ON sync_jobs (created_at DESC);
"""


def init_schema():
    with engine.begin() as conn:
        conn.execute(text(SCHEMA_SQL))
    print("Schema ensured.")


if __name__ == "__main__":
    init_schema()
