"""Analyze the DuckDB mart layer: department performance, neighborhood
comparison, and citywide monthly trend. Prints a summary report and writes
tidy result sets to data/processed/ for visualize.py to plot.
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import DATA_PROCESSED_DIR, DB_PATH

# Departments with too few closed cases produce noisy averages; excluding
# them keeps the department comparison focused on the queues that actually
# handle meaningful volume.
MIN_CLOSED_CASES_FOR_DEPT_COMPARISON = 200


def department_summary(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """
        SELECT
            department,
            department_name,
            COUNT(*) AS closed_cases,
            ROUND(AVG(response_hours), 1) AS avg_response_hours,
            ROUND(AVG(response_hours) / 24.0, 1) AS avg_response_days
        FROM mart_case_response_times
        GROUP BY department, department_name
        HAVING COUNT(*) >= ?
        ORDER BY avg_response_hours
        """,
        [MIN_CLOSED_CASES_FOR_DEPT_COMPARISON],
    ).df()


def neighborhood_comparison(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """
        SELECT
            neighborhood,
            total_cases,
            avg_response_hours,
            on_time_pct,
            most_common_case_type,
            speed_rank_citywide
        FROM mart_neighborhood_summary
        WHERE neighborhood != 'Unknown'
        ORDER BY speed_rank_citywide
        """
    ).df()


def monthly_trend(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """
        SELECT
            open_month,
            SUM(cases_opened) AS cases_opened,
            ROUND(SUM(avg_response_hours * cases_closed) / NULLIF(SUM(cases_closed), 0), 1)
                AS avg_response_hours,
            ROUND(SUM(on_time_pct * cases_opened) / NULLIF(SUM(cases_opened), 0), 1)
                AS on_time_pct
        FROM mart_dept_monthly_summary
        GROUP BY open_month
        ORDER BY open_month
        """
    ).df()


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    dept_df = department_summary(con)
    neighborhood_df = neighborhood_comparison(con)
    trend_df = monthly_trend(con)
    con.close()

    dept_df.to_csv(DATA_PROCESSED_DIR / "report_department_summary.csv", index=False)
    neighborhood_df.to_csv(DATA_PROCESSED_DIR / "report_neighborhood_summary.csv", index=False)
    trend_df.to_csv(DATA_PROCESSED_DIR / "report_monthly_trend.csv", index=False)

    pd.set_option("display.width", 120)
    print("=" * 70)
    print("DEPARTMENT RESPONSE TIME (fastest -> slowest, min "
          f"{MIN_CLOSED_CASES_FOR_DEPT_COMPARISON} closed cases)")
    print("=" * 70)
    print(dept_df.to_string(index=False))

    print("\n" + "=" * 70)
    print("NEIGHBORHOOD COMPARISON (fastest -> slowest citywide)")
    print("=" * 70)
    print(neighborhood_df.head(10).to_string(index=False))
    print("...")
    print(neighborhood_df.tail(5).to_string(index=False))

    print("\n" + "=" * 70)
    print("CITYWIDE MONTHLY TREND")
    print("=" * 70)
    print(trend_df.to_string(index=False))


if __name__ == "__main__":
    main()
