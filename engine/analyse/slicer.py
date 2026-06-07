"""
Date Slicer — Splits data into WTD, MTD, YTD, and custom ranges.

This is the core frequency handler that prevents the V1 denominator
inflation bug by strictly separating daily/weekly/monthly/yearly tasks.
"""

import pandas as pd
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


def get_date_ranges(reference_date: datetime = None) -> dict:
    """
    Calculates standard date ranges relative to a reference date.

    Args:
        reference_date: The date to calculate from (default: today).

    Returns:
        dict: {'wtd': (start, end), 'mtd': (start, end),
               'ytd': (start, end), 'today': (start, end)}
    """
    ref = reference_date or datetime.now()

    return {
        "today": (ref.replace(hour=0, minute=0, second=0), ref),
        "wtd": (ref - timedelta(days=ref.weekday()), ref),  # Monday to today
        "mtd": (ref.replace(day=1), ref),
        "ytd": (ref.replace(month=1, day=1), ref),
        "last_7d": (ref - timedelta(days=7), ref),
        "last_30d": (ref - timedelta(days=30), ref),
        "last_90d": (ref - timedelta(days=90), ref),
    }


def slice_by_date(df: pd.DataFrame, date_col: str = "date",
                  period: str = "mtd",
                  reference_date: datetime = None) -> pd.DataFrame:
    """
    Filters DataFrame to a specific date period.

    Args:
        df: Input DataFrame.
        date_col: Name of the date column.
        period: One of 'today', 'wtd', 'mtd', 'ytd', 'last_7d', 'last_30d', 'last_90d'.
        reference_date: The date to calculate from.

    Returns:
        pd.DataFrame: Filtered data.
    """
    ranges = get_date_ranges(reference_date)
    if period not in ranges:
        raise ValueError(f"Unknown period '{period}'. Use: {list(ranges.keys())}")

    start, end = ranges[period]

    # Ensure date column is datetime
    if df[date_col].dtype == "object":
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

    mask = (df[date_col] >= start) & (df[date_col] <= end)
    result = df[mask].copy()

    logger.info(
        f"Sliced [{period}]: {start.date()} → {end.date()} = {len(result)} rows"
    )
    return result


def slice_by_frequency(df: pd.DataFrame, frequency: str,
                       freq_col: str = "frequency") -> pd.DataFrame:
    """
    Filters data by task frequency to prevent denominator inflation.

    This fixes the V1 bug where weekly tasks were counted in daily reports,
    inflating the total task count and deflating completion percentages.

    Args:
        df: Input DataFrame.
        frequency: One of 'daily', 'weekly', 'monthly', 'yearly'.
        freq_col: Column containing frequency values.

    Returns:
        pd.DataFrame: Filtered to only matching frequency tasks.
    """
    if freq_col not in df.columns:
        logger.warning(f"No '{freq_col}' column found — returning all rows")
        return df

    freq_lower = frequency.lower()
    mask = df[freq_col].str.lower().str.strip() == freq_lower
    result = df[mask].copy()

    logger.info(
        f"Frequency filter [{frequency}]: {len(result)} of {len(df)} rows"
    )
    return result
