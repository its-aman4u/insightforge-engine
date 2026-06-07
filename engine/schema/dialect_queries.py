"""
Dialect Queries — DBMS-specific SQL for schema extraction.

Each dialect provides queries for: list_databases, tables, columns,
foreign_keys, indexes, and distinct_values.
"""


def get_schema_queries(dialect: str = "mysql") -> dict:
    """Returns schema extraction queries for the given dialect."""
    if dialect == "mysql":
        return _MYSQL_QUERIES
    elif dialect == "postgresql":
        return _POSTGRESQL_QUERIES
    elif dialect == "sqlite":
        return _SQLITE_QUERIES
    else:
        raise ValueError(f"Unsupported dialect: {dialect}")


_MYSQL_QUERIES = {
    "list_databases": "SHOW DATABASES",

    "tables": """
        SELECT TABLE_NAME AS table_name,
               TABLE_ROWS AS approx_rows,
               TABLE_TYPE AS table_type,
               ENGINE AS engine
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{db}'
        ORDER BY TABLE_ROWS DESC
    """,

    "columns": """
        SELECT TABLE_NAME AS table_name,
               COLUMN_NAME AS column_name,
               COLUMN_TYPE AS column_type,
               IS_NULLABLE AS is_nullable,
               COLUMN_KEY AS column_key,
               COLUMN_DEFAULT AS column_default,
               EXTRA AS extra
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = '{db}'
        ORDER BY TABLE_NAME, ORDINAL_POSITION
    """,

    "foreign_keys": """
        SELECT TABLE_NAME AS from_table,
               COLUMN_NAME AS from_column,
               REFERENCED_TABLE_NAME AS to_table,
               REFERENCED_COLUMN_NAME AS to_column,
               CONSTRAINT_NAME AS constraint_name
        FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = '{db}'
          AND REFERENCED_TABLE_NAME IS NOT NULL
        ORDER BY TABLE_NAME
    """,

    "indexes": """
        SELECT TABLE_NAME AS table_name,
               INDEX_NAME AS index_name,
               COLUMN_NAME AS column_name,
               NON_UNIQUE AS non_unique,
               SEQ_IN_INDEX AS seq
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = '{db}'
        ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX
    """,

    "distinct_values": """
        SELECT `{col}` AS value, COUNT(*) AS cnt
        FROM `{db}`.`{table}`
        GROUP BY `{col}`
        ORDER BY cnt DESC
        LIMIT 30
    """,
}


_POSTGRESQL_QUERIES = {
    "list_databases": """
        SELECT datname FROM pg_database
        WHERE datistemplate = false
        ORDER BY datname
    """,

    "tables": """
        SELECT tablename AS table_name,
               schemaname AS schema_name
        FROM pg_tables
        WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
        ORDER BY tablename
    """,

    "columns": """
        SELECT table_name, column_name, data_type AS column_type,
               is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
    """,

    "foreign_keys": """
        SELECT kcu.table_name AS from_table,
               kcu.column_name AS from_column,
               ccu.table_name AS to_table,
               ccu.column_name AS to_column,
               tc.constraint_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
        JOIN information_schema.constraint_column_usage ccu
            ON ccu.constraint_name = tc.constraint_name
        WHERE tc.constraint_type = 'FOREIGN KEY'
    """,

    "indexes": """
        SELECT tablename AS table_name,
               indexname AS index_name,
               indexdef AS index_definition
        FROM pg_indexes
        WHERE schemaname = 'public'
        ORDER BY tablename
    """,

    "distinct_values": """
        SELECT "{col}" AS value, COUNT(*) AS cnt
        FROM "{table}"
        GROUP BY "{col}"
        ORDER BY cnt DESC
        LIMIT 30
    """,
}


_SQLITE_QUERIES = {
    "list_databases": "PRAGMA database_list",

    "tables": """
        SELECT name AS table_name, type AS table_type
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """,

    "columns": "PRAGMA table_info('{table}')",

    "foreign_keys": "PRAGMA foreign_key_list('{table}')",

    "indexes": """
        SELECT name AS index_name, tbl_name AS table_name, sql
        FROM sqlite_master
        WHERE type = 'index'
        ORDER BY tbl_name
    """,

    "distinct_values": """
        SELECT "{col}" AS value, COUNT(*) AS cnt
        FROM "{table}"
        GROUP BY "{col}"
        ORDER BY cnt DESC
        LIMIT 30
    """,
}
