"""Shared connection settings for the warehouse and API."""
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_ROOT / "sql"


def database_url() -> URL:
    """Use environment variables first, then the project's ignored .env file."""
    settings = dotenv_values(PROJECT_ROOT / ".env")
    settings.update(os.environ)
    password = settings.get("POSTGRES_PASSWORD")
    if not password:
        raise ValueError("Set POSTGRES_PASSWORD in .env or the environment.")
    return URL.create(
        "postgresql+psycopg2",
        username=settings.get("POSTGRES_USER") or "sales_app",
        password=password,
        host=settings.get("POSTGRES_HOST") or "127.0.0.1",
        port=int(settings.get("POSTGRES_PORT") or "15432"),
        database=settings.get("POSTGRES_DB") or "sales_intelligence",
    )


def create_database_engine():
    return create_engine(database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 5})
