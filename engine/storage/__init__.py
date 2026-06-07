"""Storage package — Bronze (raw CSVs), Silver (DuckDB), Gold (analytics)."""
from .bronze import save_bronze, list_bronze, load_latest_bronze
from .silver import SilverDB
