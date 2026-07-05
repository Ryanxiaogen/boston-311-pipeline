"""Central configuration for the Boston 311 pipeline."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DB_DIR = ROOT_DIR / "db"
DB_PATH = DB_DIR / "boston_311.duckdb"
SQL_STAGING_DIR = ROOT_DIR / "sql" / "staging"
SQL_MARTS_DIR = ROOT_DIR / "sql" / "marts"
CHARTS_DIR = ROOT_DIR / "charts"

# Analyze Boston (CKAN) 311 Service Requests dataset.
# Each year is published as a separate CKAN resource whose underlying CSV
# download URL is a rotating temp filename, so we resolve it at runtime
# via the resource_show API instead of hardcoding a link that will go stale.
CKAN_BASE_URL = "https://data.boston.gov"
CKAN_RESOURCE_SHOW = f"{CKAN_BASE_URL}/api/3/action/resource_show"

# Two most recent full years, enough for a meaningful monthly trend
# while keeping the portfolio project's data footprint reasonable.
YEARLY_RESOURCE_IDS = {
    2023: "e6013a93-1321-4f2a-bf91-8d8a02f1e62f",
    2024: "dff4d804-5031-443a-8409-8344efd0e5c8",
}

RAW_CSV_PATTERN = "311_{year}.csv"
CLEANED_CSV_NAME = "311_cleaned.csv"
