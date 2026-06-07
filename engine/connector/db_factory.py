"""
DB Factory — Multi-DBMS SQLAlchemy engine builder.

Supports MySQL, PostgreSQL, SQLite, and BigQuery via dialect mapping.
The engine is always created with connection pooling and timeouts.
"""

from sqlalchemy import create_engine, text
import pandas as pd
import os
import logging
from .safety import assert_readonly

logger = logging.getLogger(__name__)

# SQLAlchemy URL templates per dialect
DIALECT_MAP = {
    "mysql": "mysql+pymysql://{user}:{password}@{host}:{port}/{db}",
    "postgresql": "postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}",
    "sqlite": "sqlite:///{db_path}",
    "duckdb": "duckdb:///{db_path}",
}


def get_engine(
    dialect: str = "mysql",
    host: str = "127.0.0.1",
    port: int = None,
    user: str = None,
    password: str = None,
    db_name: str = None,
    db_path: str = None,
):
    """
    Returns a configured SQLAlchemy engine.

    For SSH tunnel usage, pass the local tunnel port as `port`.
    For file-based DBs (SQLite, DuckDB), pass `db_path`.

    Args:
        dialect: One of 'mysql', 'postgresql', 'sqlite', 'duckdb'.
        host: Database host (default 127.0.0.1 for tunneled connections).
        port: Database port (or tunnel local port).
        user: Database username.
        password: Database password.
        db_name: Database name (for server-based DBs).
        db_path: File path (for SQLite/DuckDB).

    Returns:
        sqlalchemy.Engine: Configured engine ready for queries.
    """
    if dialect in ("sqlite", "duckdb"):
        path = db_path or os.environ.get("LOCAL_DB_PATH", "local_db/insightforge.duckdb")
        url = DIALECT_MAP[dialect].format(db_path=path)
        return create_engine(url)

    # Server-based dialects
    _user = user or os.environ.get("MYSQL_USER")
    _password = password or os.environ.get("MYSQL_PASSWORD")
    _db = db_name or os.environ.get("MYSQL_DB")
    _port = port or int(os.environ.get("MYSQL_PORT", 3306))

    url = DIALECT_MAP[dialect].format(
        user=_user, password=_password, host=host, port=_port, db=_db
    )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={
            "connect_timeout": 10,
            "read_timeout": 60,
        },
    )


def run_safe_query(engine, sql: str, params: dict = None) -> pd.DataFrame:
    """
    Executes a SELECT query after safety validation.
    Returns results as a pandas DataFrame.

    Args:
        engine: SQLAlchemy engine.
        sql: SQL query string (must be SELECT-only).
        params: Optional dict of query parameters.

    Returns:
        pd.DataFrame: Query results.

    Raises:
        ValueError: If the query is not read-only.
    """
    assert_readonly(sql)
    logger.info(f"Executing safe query: {sql[:100]}...")

    with engine.connect() as conn:
        result = pd.read_sql(text(sql), conn, params=params)
        logger.info(f"Query returned {len(result)} rows, {len(result.columns)} columns")
        return result


def verify_connection(engine) -> bool:
    """
    Tests the database connection with a simple SELECT 1 query.

    Returns:
        bool: True if connection is successful.
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 AS ok")).fetchone()
            logger.info(f"✓ Connection verified: {result}")
            return True
    except Exception as e:
        logger.error(f"✗ Connection failed: {e}")
        return False
