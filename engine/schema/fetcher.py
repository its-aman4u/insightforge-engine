"""
Schema Fetcher — Extracts full database schema into structured CSVs.

Handles multi-DB discovery: iterates ALL databases in a DBMS,
extracts tables, columns, foreign keys, indexes, and sample values.
Stores results per-DB in the schema registry.

Supports MySQL, PostgreSQL, and SQLite via dialect-specific queries.
"""

import pandas as pd
import os
import logging
from pathlib import Path
from ..connector.db_factory import run_safe_query
from .dialect_queries import get_schema_queries

logger = logging.getLogger(__name__)


def discover_databases(engine, dialect: str = "mysql") -> list:
    """
    Lists all databases in the DBMS server.
    Filters out system databases.

    Returns:
        list: Database names.
    """
    queries = get_schema_queries(dialect)
    df = run_safe_query(engine, queries["list_databases"])

    # Filter out system databases
    system_dbs = {"information_schema", "performance_schema", "mysql", "sys",
                  "pg_catalog", "pg_toast", "template0", "template1"}

    databases = [row for row in df.iloc[:, 0].tolist()
                 if row.lower() not in system_dbs]

    logger.info(f"Discovered {len(databases)} user databases: {databases}")
    return databases


def extract_schema(engine, db_name: str, dialect: str = "mysql",
                   output_dir: str = None) -> dict:
    """
    Extracts full schema for a single database into 5 CSVs.

    Args:
        engine: SQLAlchemy engine connected to the target DB.
        db_name: Name of the database to extract.
        dialect: DBMS dialect ('mysql', 'postgresql', 'sqlite').
        output_dir: Directory to save CSVs (default: docs/schema_registry/{db_name}/).

    Returns:
        dict: {'tables': df, 'columns': df, 'foreign_keys': df,
               'indexes': df, 'sample_values': df}
    """
    queries = get_schema_queries(dialect)
    out_dir = Path(output_dir or f"docs/schema_registry/{db_name}")
    out_dir.mkdir(parents=True, exist_ok=True)

    results = {}

    # 1. Tables with row counts
    logger.info(f"[{db_name}] Extracting tables...")
    tables_sql = queries["tables"].format(db=db_name)
    results["tables"] = run_safe_query(engine, tables_sql)
    results["tables"].to_csv(out_dir / "tables.csv", index=False)

    # 2. All columns with types
    logger.info(f"[{db_name}] Extracting columns...")
    columns_sql = queries["columns"].format(db=db_name)
    results["columns"] = run_safe_query(engine, columns_sql)
    results["columns"].to_csv(out_dir / "columns.csv", index=False)

    # 3. Foreign keys
    logger.info(f"[{db_name}] Extracting foreign keys...")
    fk_sql = queries["foreign_keys"].format(db=db_name)
    results["foreign_keys"] = run_safe_query(engine, fk_sql)
    results["foreign_keys"].to_csv(out_dir / "foreign_keys.csv", index=False)

    # 4. Indexes
    logger.info(f"[{db_name}] Extracting indexes...")
    idx_sql = queries["indexes"].format(db=db_name)
    results["indexes"] = run_safe_query(engine, idx_sql)
    results["indexes"].to_csv(out_dir / "indexes.csv", index=False)

    # 5. Sample distinct values for key columns
    logger.info(f"[{db_name}] Extracting sample values...")
    sample_rows = []
    for _, row in results["columns"].iterrows():
        table = row.iloc[0]
        col = row.iloc[1]
        col_type = str(row.iloc[2]).lower()
        # Only sample small cardinality columns (not text/blob)
        if any(t in col_type for t in ["int", "varchar", "enum", "tinyint"]):
            try:
                sample_sql = queries["distinct_values"].format(
                    db=db_name, table=table, col=col
                )
                sample_df = run_safe_query(engine, sample_sql)
                for _, s_row in sample_df.iterrows():
                    sample_rows.append({
                        "table": table, "column": col,
                        "value": s_row.iloc[0], "count": s_row.iloc[1]
                    })
            except Exception as e:
                logger.debug(f"Skipping sample for {table}.{col}: {e}")

    results["sample_values"] = pd.DataFrame(sample_rows)
    results["sample_values"].to_csv(out_dir / "sample_values.csv", index=False)

    logger.info(
        f"[{db_name}] Schema extracted: "
        f"{len(results['tables'])} tables, "
        f"{len(results['columns'])} columns, "
        f"{len(results['foreign_keys'])} FKs"
    )
    return results


def extract_all_schemas(engine, dialect: str = "mysql",
                        output_base: str = "docs/schema_registry") -> dict:
    """
    Discovers all databases and extracts schema for each.

    Returns:
        dict: {db_name: schema_dict, ...}
    """
    databases = discover_databases(engine, dialect)
    all_schemas = {}

    for db_name in databases:
        logger.info(f"Extracting schema for database: {db_name}")
        out_dir = os.path.join(output_base, db_name)
        all_schemas[db_name] = extract_schema(
            engine, db_name, dialect, out_dir
        )

    return all_schemas
