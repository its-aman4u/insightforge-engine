"""
Safety Guard — Ensures all queries are read-only.

Every query passes through assert_readonly() before execution.
This is the last line of defense against accidental writes.
"""

import re
import logging

logger = logging.getLogger(__name__)

# Patterns that indicate a write operation
_WRITE_PATTERNS = [
    r"\bINSERT\b",
    r"\bUPDATE\b",
    r"\bDELETE\b",
    r"\bDROP\b",
    r"\bALTER\b",
    r"\bCREATE\b",
    r"\bTRUNCATE\b",
    r"\bREPLACE\b",
    r"\bRENAME\b",
    r"\bGRANT\b",
    r"\bREVOKE\b",
    r"\bLOCK\b",
    r"\bUNLOCK\b",
    r"\bCALL\b",
    r"\bEXEC(UTE)?\b",
    r"\bMERGE\b",
    r"\bLOAD\s+DATA\b",
]

_WRITE_REGEX = re.compile(
    "|".join(_WRITE_PATTERNS),
    re.IGNORECASE | re.MULTILINE,
)


def assert_readonly(sql: str) -> None:
    """
    Raises ValueError if SQL contains any write operation.

    This runs on EVERY query before execution — both on production
    DB (via SSH) and local DuckDB.

    Args:
        sql: The SQL query string to validate.

    Raises:
        ValueError: If a write pattern is detected.
    """
    # Strip comments before checking
    cleaned = re.sub(r"--.*$", "", sql, flags=re.MULTILINE)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)

    match = _WRITE_REGEX.search(cleaned)
    if match:
        blocked_keyword = match.group().upper()
        logger.warning(f"BLOCKED: Write operation detected — {blocked_keyword}")
        raise ValueError(
            f"🚫 SAFETY BLOCK: Query contains '{blocked_keyword}'. "
            f"Only SELECT queries are allowed on production databases. "
            f"Full query: {sql[:200]}..."
        )


def safe_table_name(name: str) -> str:
    """
    Sanitizes a table name to prevent SQL injection.
    Only allows alphanumeric, underscores, and dots (for schema.table).

    Args:
        name: Raw table name string.

    Returns:
        Sanitized table name.

    Raises:
        ValueError: If the name contains dangerous characters.
    """
    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_.]*$", name):
        raise ValueError(
            f"🚫 Invalid table name: '{name}'. "
            f"Only letters, numbers, underscores, and dots allowed."
        )
    return name
