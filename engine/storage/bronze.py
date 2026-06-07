"""
Bronze Storage — Raw data archival with timestamps.

Every piece of data fetched from a source DB is first saved here
as a timestamped CSV. This is the immutable audit trail.
NEVER delete or overwrite Bronze files.
"""

import pandas as pd
from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/raw")


def save_bronze(df: pd.DataFrame, name: str, tag: str = None) -> Path:
    """
    Saves a DataFrame to Bronze layer with timestamp.

    Args:
        df: Data to archive.
        name: Base name (e.g., 'reports', 'sites').
        tag: Optional tag (e.g., '2026-05', 'backfill').

    Returns:
        Path: The saved file path.
    """
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    tag_str = f"_{tag}" if tag else ""
    filename = f"{name}{tag_str}_{ts}.csv"
    filepath = BRONZE_DIR / filename

    df.to_csv(filepath, index=False, encoding="utf-8")
    logger.info(f"Bronze saved: {filepath} ({len(df)} rows, {len(df.columns)} cols)")

    return filepath


def list_bronze(name_filter: str = None) -> list:
    """
    Lists all Bronze files, optionally filtered by name.

    Returns:
        list: List of Path objects sorted by modification time (newest first).
    """
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(BRONZE_DIR.glob("*.csv"), key=lambda f: f.stat().st_mtime, reverse=True)

    if name_filter:
        files = [f for f in files if name_filter in f.stem]

    return files


def load_latest_bronze(name: str) -> pd.DataFrame:
    """
    Loads the most recent Bronze CSV matching the given name.

    Returns:
        pd.DataFrame: The loaded data.
    """
    files = list_bronze(name)
    if not files:
        raise FileNotFoundError(f"No Bronze files found matching '{name}'")

    latest = files[0]
    logger.info(f"Loading latest Bronze: {latest}")
    return pd.read_csv(latest)
