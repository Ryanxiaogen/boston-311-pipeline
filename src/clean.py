"""Clean raw Analyze Boston 311 CSVs into a single analysis-ready file.

Design decisions (documented here since they shape every downstream number):
- Response-time math (open->closed duration) is deliberately NOT computed
  here. It's done in SQL (sql/staging/stg_311_requests.sql) with CTEs, so
  the transformation logic lives in one layer instead of being split
  across Python and SQL.
- Rows are dropped only for clear data-quality problems: missing case id,
  missing open_dt, missing department, or internal "Test" records. We do
  NOT drop long-running cases (some legitimately stay open for months) -
  that's left to analysis-time filtering so the decision is visible and
  adjustable rather than baked into the cleaned file.
- Columns that aren't used anywhere downstream (photo URLs, WKB geometry,
  fine-grained district/ward/precinct codes) are dropped to keep the
  DuckDB load lean.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import CLEANED_CSV_NAME, DATA_PROCESSED_DIR, DATA_RAW_DIR, YEARLY_RESOURCE_IDS

KEEP_COLUMNS = [
    "case_enquiry_id",
    "open_dt",
    "sla_target_dt",
    "closed_dt",
    "on_time",
    "case_status",
    "closure_reason",
    "subject",
    "reason",
    "type",
    "department",
    "neighborhood",
    "location_street_name",
    "location_zipcode",
    "latitude",
    "longitude",
    "source",
]

DATE_COLUMNS = ["open_dt", "sla_target_dt", "closed_dt"]

# Common Boston 311 department codes mapped to readable names, for chart
# labeling. Codes not in this table (rare, low-volume queues) fall back
# to their raw code rather than guessing a name.
DEPARTMENT_NAMES = {
    "PWDx": "Public Works Department",
    "BTDT": "Transportation Department",
    "PARK": "Parks & Recreation Department",
    "ISD": "Inspectional Services Department",
    "INFO": "Mayor's 24 Hour Hotline",
    "GEN_": "General Services Department",
    "BWSC": "Water & Sewer Commission",
    "PROP": "Property Management",
    "ANML": "Animal Control",
    "BPD_": "Police Department",
    "BPS_": "Public Schools",
    "BHA_": "Housing Authority",
    "ONS_": "Neighborhood Services",
    "DND_": "Neighborhood Development",
    "DISB": "Disabilities Commission",
}


def load_raw() -> pd.DataFrame:
    frames = []
    for year in YEARLY_RESOURCE_IDS:
        path = DATA_RAW_DIR / f"311_{year}.csv"
        frames.append(pd.read_csv(path, usecols=KEEP_COLUMNS, low_memory=False))
    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    for col in ["department", "neighborhood", "subject", "reason", "type", "source"]:
        df[col] = df[col].astype("string").str.strip()

    df["neighborhood"] = df["neighborhood"].fillna("Unknown")
    df["neighborhood"] = df["neighborhood"].replace("", "Unknown")

    df = df.dropna(subset=["case_enquiry_id", "open_dt", "department"])
    df = df[df["department"] != "Test"]
    df = df.drop_duplicates(subset=["case_enquiry_id"], keep="first")

    df["department_name"] = df["department"].map(DEPARTMENT_NAMES).fillna(df["department"])

    return df.reset_index(drop=True)


def main() -> Path:
    raw = load_raw()
    cleaned = clean(raw)

    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    dest = DATA_PROCESSED_DIR / CLEANED_CSV_NAME
    cleaned.to_csv(dest, index=False)
    print(f"[done] wrote {len(cleaned):,} rows ({len(raw) - len(cleaned):,} dropped) -> {dest}")
    return dest


if __name__ == "__main__":
    main()
