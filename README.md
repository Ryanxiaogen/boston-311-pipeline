# Boston 311 Service Request Pipeline

An end-to-end data pipeline that downloads, cleans, models, and analyzes two
years of Boston's 311 non-emergency service request data (2023-2024, ~549K
requests) to answer a simple operational question: **which departments and
neighborhoods get service requests closed fastest, and is that changing over
time?**

Built as a portfolio project to demonstrate a full analyst toolkit: Python for
ingestion/cleaning, SQL (DuckDB) for layered transformation with CTEs and
window functions, and matplotlib for communicating results.

## Architecture

```mermaid
flowchart LR
    A["Analyze Boston\n(CKAN API)"] -->|download.py| B["data/raw/\n311_2023.csv, 311_2024.csv"]
    B -->|"clean.py (pandas)"| C["data/processed/\n311_cleaned.csv"]
    C -->|load_duckdb.py| D[("raw_311_cleaned")]
    D -->|stg_311_requests.sql| E[("staging:\nstg_311_requests")]
    E -->|"mart_*.sql\n(CTEs + window fns)"| F[("marts:\ncase_response_times\ndept_monthly_summary\nneighborhood_summary")]
    F -->|analyze.py| G["data/processed/\nreport_*.csv"]
    G -->|"visualize.py\n(matplotlib)"| H["charts/*.png"]
```

The DuckDB layer follows a staging -> mart pattern: staging does one job
(type casting, standardization, and computing `response_hours` **once** so
every mart shares the same definition), and each mart layers a CTE + window
function on top for a specific analytical question.

## Data source

[Analyze Boston](https://data.boston.gov/dataset/311-service-requests) publishes
311 requests as one CKAN resource per year. The direct CSV link for a resource
is a rotating temp filename that changes whenever the city re-exports it, so
`download.py` resolves the current URL at runtime via the CKAN `resource_show`
API rather than hardcoding a link that would eventually 404. The pipeline pulls
2023 and 2024 (the two most recent complete years at time of writing) - enough
history for a real monthly trend without an unwieldy download.

## SQL techniques demonstrated

Each mart is a CTE feeding a window function, not just a `GROUP BY`:

```sql
-- mart_dept_monthly_summary.sql (excerpt)
WITH monthly AS (
    SELECT department, open_month, ROUND(AVG(response_hours), 2) AS avg_response_hours, ...
    FROM stg_311_requests
    GROUP BY department, department_name, open_month
)
SELECT
    *,
    LAG(avg_response_hours) OVER (PARTITION BY department ORDER BY open_month)
        AS prev_month_avg_response_hours,
    RANK() OVER (PARTITION BY open_month ORDER BY avg_response_hours ASC)
        AS speed_rank_this_month
FROM monthly;
```

| Mart | Window functions used | What it answers |
|---|---|---|
| `mart_case_response_times` | `AVG() OVER`, `RANK() OVER`, `PERCENT_RANK() OVER` (partitioned by department) | How does this specific case compare to its department's average? |
| `mart_dept_monthly_summary` | `LAG() OVER` (partitioned by department), `RANK() OVER` (partitioned by month) | Is a department getting faster or slower month over month, and how does it rank against peers that month? |
| `mart_neighborhood_summary` | `ROW_NUMBER() OVER` (top case type per neighborhood), `RANK()` / `PERCENT_RANK() OVER` (citywide) | Which neighborhood has the most/least backlog, and what's its #1 complaint type? |

## Key findings

- **Public Works closes the highest volume of requests (247K cases) in an
  average of 4.6 days** - the busiest queue is also one of the fastest.
  Property Management (76.5 days) and Parks & Recreation (42.5 days) are the
  clear outliers on the slow end.
- General Services shows a 0.1-day average, which reads less like genuine
  same-day service and more like a queue used for auto-closed or
  administrative tickets - flagged here rather than taken at face value (see
  Caveats).
- **Response time varies more than 8x by neighborhood**: Chestnut Hill
  (2.3 days) vs. West Roxbury (18.2 days), though Chestnut Hill's figure
  rests on only 21 total cases and shouldn't be read as a reliable citywide
  best performer.
- **Parking Enforcement is the single most common request type in 20 of 23
  neighborhoods**, making it the dominant driver of overall city volume.
- The citywide monthly average appears to drop steadily through 2024 (16.7
  days -> 1.7 days) - see the caveat below before reading this as
  departments genuinely getting faster.

![Department response time](charts/dept_avg_response_time.png)
![Neighborhood comparison](charts/neighborhood_comparison.png)
![Monthly trend](charts/monthly_trend.png)

### Caveats

- **Closed-cases-only bias in the monthly trend.** Average response time is
  computed only over cases that have a `closed_dt`. Recently-opened cohorts
  have had less time to accumulate their slow/stalled cases, and a
  meaningful share of cases (~14% of 2024 volume) are still open. This
  mechanically deflates the apparent response time for the most recent
  months in the trend chart - it is a real pattern in the data cleaning
  logic, not necessarily a real operational speedup.
- **Small-sample neighborhoods.** A handful of neighborhoods (e.g. Chestnut
  Hill) have very low case volume, so their average response time is more
  sensitive to a few slow or fast outlier cases than high-volume
  neighborhoods.
- Negative-duration cases (`closed_dt` before `open_dt` - clock skew /
  data-entry errors) are dropped in the staging layer rather than clamped,
  so they don't silently distort any average.

## Project structure

```
boston-311-pipeline/
├── config.py                  # Paths, CKAN resource ids, shared constants
├── src/
│   ├── download.py             # Resolves + downloads yearly CSVs from Analyze Boston
│   ├── clean.py                # pandas cleaning -> data/processed/311_cleaned.csv
│   ├── load_duckdb.py          # Loads cleaned CSV, runs staging + mart SQL
│   ├── analyze.py              # Queries marts, writes report_*.csv, prints summary
│   └── visualize.py            # matplotlib charts -> charts/
├── sql/
│   ├── staging/stg_311_requests.sql
│   └── marts/
│       ├── mart_case_response_times.sql
│       ├── mart_dept_monthly_summary.sql
│       └── mart_neighborhood_summary.sql
├── charts/                     # Generated PNGs
├── tests/test_clean.py         # Unit tests for the cleaning logic
├── data/                       # raw/ and processed/ CSVs (gitignored, reproducible)
└── db/boston_311.duckdb        # Generated by load_duckdb.py (gitignored)
```

## Running it

```bash
pip install -r requirements.txt

python src/download.py      # -> data/raw/311_2023.csv, 311_2024.csv (~330 MB total)
python src/clean.py         # -> data/processed/311_cleaned.csv
python src/load_duckdb.py   # -> db/boston_311.duckdb (staging + mart tables)
python src/analyze.py       # -> data/processed/report_*.csv + printed summary
python src/visualize.py     # -> charts/*.png
```

Each step is idempotent and reads the previous step's output from disk, so
any stage can be re-run independently once its inputs exist.

Run the tests with:

```bash
python -m pytest tests/
```

## Tech stack

Python (pandas, requests) · DuckDB · SQL (CTEs, window functions) ·
matplotlib · pytest
