-- Department x month mart: volume, average response time, on-time rate,
-- month-over-month change (LAG), and each month's cross-department speed
-- ranking (RANK).
CREATE OR REPLACE TABLE mart_dept_monthly_summary AS
WITH monthly AS (
    SELECT
        department,
        department_name,
        open_month,
        COUNT(*) AS cases_opened,
        SUM(CASE WHEN is_closed THEN 1 ELSE 0 END) AS cases_closed,
        ROUND(AVG(response_hours), 2) AS avg_response_hours,
        ROUND(100.0 * SUM(CASE WHEN on_time = 'ONTIME' THEN 1 ELSE 0 END) / COUNT(*), 1)
            AS on_time_pct
    FROM stg_311_requests
    GROUP BY department, department_name, open_month
)
SELECT
    *,
    LAG(avg_response_hours) OVER (PARTITION BY department ORDER BY open_month)
        AS prev_month_avg_response_hours,
    ROUND(
        avg_response_hours
            - LAG(avg_response_hours) OVER (PARTITION BY department ORDER BY open_month),
        2
    ) AS response_hours_mom_change,
    RANK() OVER (PARTITION BY open_month ORDER BY avg_response_hours ASC)
        AS speed_rank_this_month
FROM monthly
ORDER BY department, open_month;
