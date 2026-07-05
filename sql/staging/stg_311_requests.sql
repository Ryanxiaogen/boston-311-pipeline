-- Staging layer: typed, standardized 311 requests with derived response-time
-- fields. Reads from raw_311_cleaned (loaded by load_duckdb.py from the
-- cleaned CSV) and is the single source of response_hours math for every
-- downstream mart.
CREATE OR REPLACE TABLE stg_311_requests AS
WITH base AS (
    SELECT
        case_enquiry_id,
        open_dt::TIMESTAMP AS open_dt,
        sla_target_dt::TIMESTAMP AS sla_target_dt,
        closed_dt::TIMESTAMP AS closed_dt,
        on_time,
        case_status,
        closure_reason,
        subject,
        reason,
        type,
        department,
        department_name,
        neighborhood,
        location_street_name,
        location_zipcode,
        latitude,
        longitude,
        source
    FROM raw_311_cleaned
)
SELECT
    *,
    (case_status = 'Closed' AND closed_dt IS NOT NULL) AS is_closed,
    CASE
        WHEN case_status = 'Closed' AND closed_dt IS NOT NULL
            THEN date_diff('second', open_dt, closed_dt) / 3600.0
        ELSE NULL
    END AS response_hours,
    date_trunc('month', open_dt) AS open_month
FROM base
-- Drop the handful of records where closed_dt precedes open_dt: clock-skew
-- / data-entry errors, not real negative-duration service requests.
WHERE closed_dt IS NULL OR closed_dt >= open_dt;
