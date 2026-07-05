"""Load the cleaned CSV into DuckDB and build the staging + mart layers.

Layering:
  raw_311_cleaned (loaded from CSV)
    -> sql/staging/*.sql   (typed, standardized, one row per case)
    -> sql/marts/*.sql     (aggregated / analysis-ready, CTEs + window fns)
"""
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import CLEANED_CSV_NAME, DATA_PROCESSED_DIR, DB_PATH, SQL_MARTS_DIR, SQL_STAGING_DIR


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    print(f"[sql] {path.parent.name}/{path.name}")
    con.execute(path.read_text(encoding="utf-8"))


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned_csv = DATA_PROCESSED_DIR / CLEANED_CSV_NAME
    if not cleaned_csv.exists():
        raise FileNotFoundError(f"{cleaned_csv} not found - run src/clean.py first")

    con = duckdb.connect(str(DB_PATH))
    con.execute(
        "CREATE OR REPLACE TABLE raw_311_cleaned AS "
        f"SELECT * FROM read_csv_auto('{cleaned_csv.as_posix()}')"
    )

    for sql_file in sorted(SQL_STAGING_DIR.glob("*.sql")):
        run_sql_file(con, sql_file)

    for sql_file in sorted(SQL_MARTS_DIR.glob("*.sql")):
        run_sql_file(con, sql_file)

    row_count = con.execute("SELECT COUNT(*) FROM stg_311_requests").fetchone()[0]
    print(f"[done] {row_count:,} rows loaded into {DB_PATH}")
    con.close()


if __name__ == "__main__":
    main()
