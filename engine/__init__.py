"""
InsightForge Engine — A reusable, multi-DBMS analytics engine.

This package provides:
- Secure SSH-tunneled database connections
- Schema discovery and extraction
- Data ingestion, cleaning, and storage (Bronze → Silver → Gold)
- Analytics (MTD/YTD/WTD) and anomaly detection
- Email reporting with Jinja2 templates

Usage:
    from engine.connector import open_tunnel, get_engine, run_safe_query
    from engine.storage import save_bronze, write_silver
    from engine.analyse import slice_dates, aggregate_scores
"""

__version__ = "0.1.0"
__author__ = "InsightForge"
