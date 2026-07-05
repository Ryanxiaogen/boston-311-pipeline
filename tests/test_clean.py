import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from src.clean import KEEP_COLUMNS, clean


def make_raw(rows):
    """Build a raw dataframe with all KEEP_COLUMNS, defaulting unset fields to None."""
    return pd.DataFrame([{col: row.get(col) for col in KEEP_COLUMNS} for row in rows])


def test_drops_rows_missing_required_fields():
    raw = make_raw([
        {"case_enquiry_id": 1, "open_dt": "2024-01-01 00:00:00", "department": "PWDx"},
        {"case_enquiry_id": None, "open_dt": "2024-01-01 00:00:00", "department": "PWDx"},
        {"case_enquiry_id": 2, "open_dt": None, "department": "PWDx"},
        {"case_enquiry_id": 3, "open_dt": "2024-01-01 00:00:00", "department": None},
    ])
    result = clean(raw)
    assert result["case_enquiry_id"].tolist() == [1]


def test_drops_test_department_records():
    raw = make_raw([
        {"case_enquiry_id": 1, "open_dt": "2024-01-01 00:00:00", "department": "PWDx"},
        {"case_enquiry_id": 2, "open_dt": "2024-01-01 00:00:00", "department": "Test"},
    ])
    result = clean(raw)
    assert result["case_enquiry_id"].tolist() == [1]


def test_dedupes_on_case_enquiry_id():
    raw = make_raw([
        {"case_enquiry_id": 1, "open_dt": "2024-01-01 00:00:00", "department": "PWDx"},
        {"case_enquiry_id": 1, "open_dt": "2024-01-02 00:00:00", "department": "PWDx"},
    ])
    result = clean(raw)
    assert len(result) == 1


def test_neighborhood_null_becomes_unknown():
    raw = make_raw([
        {"case_enquiry_id": 1, "open_dt": "2024-01-01 00:00:00", "department": "PWDx", "neighborhood": None},
    ])
    result = clean(raw)
    assert result.loc[0, "neighborhood"] == "Unknown"


def test_department_name_mapping_falls_back_to_code():
    raw = make_raw([
        {"case_enquiry_id": 1, "open_dt": "2024-01-01 00:00:00", "department": "PWDx"},
        {"case_enquiry_id": 2, "open_dt": "2024-01-01 00:00:00", "department": "ZZZZ"},
    ])
    result = clean(raw)
    result = result.set_index("case_enquiry_id")
    assert result.loc[1, "department_name"] == "Public Works Department"
    assert result.loc[2, "department_name"] == "ZZZZ"


def test_open_dt_is_parsed_to_datetime():
    raw = make_raw([
        {"case_enquiry_id": 1, "open_dt": "2024-01-01 00:00:00", "department": "PWDx"},
    ])
    result = clean(raw)
    assert pd.api.types.is_datetime64_any_dtype(result["open_dt"])
