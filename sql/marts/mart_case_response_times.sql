-- Case-level mart: every closed case with its response time plus
-- department-relative context computed via window functions.
CREATE OR REPLACE TABLE mart_case_response_times AS
WITH closed_cases AS (
    SELECT
        case_enquiry_id,
        department,
        department_name,
        neighborhood,
        subject,
        reason,
        type,
        open_dt,
        closed_dt,
        open_month,
        on_time,
        response_hours
    FROM stg_311_requests
    WHERE is_closed AND response_hours IS NOT NULL
)
SELECT
    *,
    ROUND(AVG(response_hours) OVER (PARTITION BY department), 2)
        AS dept_avg_response_hours,
    ROUND(response_hours - AVG(response_hours) OVER (PARTITION BY department), 2)
        AS hours_vs_dept_avg,
    RANK() OVER (PARTITION BY department ORDER BY response_hours DESC)
        AS slowest_rank_in_dept,
    ROUND(PERCENT_RANK() OVER (PARTITION BY department ORDER BY response_hours), 4)
        AS response_percentile_in_dept
FROM closed_cases;
