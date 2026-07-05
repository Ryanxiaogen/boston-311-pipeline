-- Neighborhood mart: case volume, average response time, on-time rate,
-- most common request type (ROW_NUMBER), and a citywide speed ranking
-- (RANK + PERCENT_RANK) for cross-neighborhood comparison.
CREATE OR REPLACE TABLE mart_neighborhood_summary AS
WITH neighborhood_agg AS (
    SELECT
        neighborhood,
        COUNT(*) AS total_cases,
        SUM(CASE WHEN is_closed THEN 1 ELSE 0 END) AS closed_cases,
        ROUND(AVG(response_hours), 2) AS avg_response_hours,
        ROUND(100.0 * SUM(CASE WHEN on_time = 'ONTIME' THEN 1 ELSE 0 END) / COUNT(*), 1)
            AS on_time_pct
    FROM stg_311_requests
    GROUP BY neighborhood
),
case_type_counts AS (
    SELECT neighborhood, type, COUNT(*) AS cnt
    FROM stg_311_requests
    GROUP BY neighborhood, type
),
top_case_type AS (
    SELECT
        neighborhood,
        type,
        ROW_NUMBER() OVER (PARTITION BY neighborhood ORDER BY cnt DESC) AS rn
    FROM case_type_counts
)
SELECT
    n.*,
    t.type AS most_common_case_type,
    RANK() OVER (ORDER BY n.avg_response_hours ASC) AS speed_rank_citywide,
    ROUND(PERCENT_RANK() OVER (ORDER BY n.avg_response_hours), 4)
        AS response_percentile_citywide
FROM neighborhood_agg n
LEFT JOIN top_case_type t ON n.neighborhood = t.neighborhood AND t.rn = 1
ORDER BY n.avg_response_hours;
