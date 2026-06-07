"""
Silver Storage — Local analytical database (DuckDB).

Cleaned data is stored here for fast local querying.
Supports incremental upserts and full table replacements.
"""

import duckdb
import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = "local_db/insightforge.duckdb"


class SilverDB:
    """
    Manages the local DuckDB analytical database.

    Usage:
        db = SilverDB()
        db.write_table(df, "reports_clean")
        df = db.query("SELECT * FROM reports_clean WHERE date >= '2026-05-01'")
    """

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DEFAULT_DB_PATH
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = duckdb.connect(self.db_path)
        logger.info(f"Silver DB connected: {self.db_path}")

    def write_table(self, df: pd.DataFrame, table_name: str,
                    mode: str = "replace") -> int:
        """
        Writes a DataFrame to a DuckDB table.

        Args:
            df: Data to write.
            table_name: Target table name.
            mode: 'replace' (drop + create) or 'append'.

        Returns:
            int: Number of rows written.
        """
        if mode == "replace":
            self.conn.execute(f"DROP TABLE IF EXISTS {table_name}")
            self.conn.execute(
                f"CREATE TABLE {table_name} AS SELECT * FROM df"
            )
        elif mode == "append":
            try:
                self.conn.execute(
                    f"INSERT INTO {table_name} SELECT * FROM df"
                )
            except duckdb.CatalogException:
                # Table doesn't exist yet — create it
                self.conn.execute(
                    f"CREATE TABLE {table_name} AS SELECT * FROM df"
                )

        count = self.conn.execute(
            f"SELECT COUNT(*) FROM {table_name}"
        ).fetchone()[0]
        logger.info(f"Silver [{table_name}]: {count} total rows (mode={mode})")
        return count

    def upsert_by_id(self, df: pd.DataFrame, table_name: str,
                     id_column: str = "id") -> int:
        """
        Upserts data — inserts new rows, skips existing ones by ID.
        Used for incremental fetches to avoid duplicates.

        Args:
            df: New data to upsert.
            table_name: Target table.
            id_column: Column to check for duplicates.

        Returns:
            int: Number of new rows added.
        """
        try:
            existing_ids = self.conn.execute(
                f"SELECT DISTINCT {id_column} FROM {table_name}"
            ).fetchdf()
            existing_set = set(existing_ids[id_column].tolist())
            new_rows = df[~df[id_column].isin(existing_set)]
        except duckdb.CatalogException:
            # Table doesn't exist — all rows are new
            new_rows = df

        if len(new_rows) > 0:
            self.write_table(new_rows, table_name, mode="append")
            logger.info(f"Upserted {len(new_rows)} new rows into {table_name}")
        else:
            logger.info(f"No new rows to upsert into {table_name}")

        return len(new_rows)

    def query(self, sql: str) -> pd.DataFrame:
        """
        Execute a read-only query against the local Silver DB.

        Args:
            sql: DuckDB SQL query.

        Returns:
            pd.DataFrame: Query results.
        """
        return self.conn.execute(sql).fetchdf()

    def list_tables(self) -> list:
        """Lists all tables in the Silver DB."""
        result = self.conn.execute("SHOW TABLES").fetchdf()
        return result.iloc[:, 0].tolist() if len(result) > 0 else []

    def get_max_date(self, table_name: str, date_col: str = "date") -> str:
        """
        Returns the maximum date value in a table.
        Used for incremental fetch — 'give me everything after this date'.
        """
        try:
            result = self.conn.execute(
                f"SELECT MAX({date_col}) FROM {table_name}"
            ).fetchone()
            return result[0] if result else None
        except Exception:
            return None

    def close(self):
        """Close the DuckDB connection."""
        self.conn.close()
        logger.info("Silver DB connection closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
