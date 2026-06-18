WITH adm AS (
    SELECT * FROM {{ ref('stg_admissions') }}
)

SELECT
    outcome,
    COUNT(*)                                    AS total_patients,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        1
    )                                           AS pct_of_total,
    ROUND(AVG(length_of_stay_days), 1)          AS avg_los_days,
    SUM(CASE WHEN emergency THEN 1 ELSE 0 END)  AS emergency_cases,
    MIN(length_of_stay_days)                    AS min_los,
    MAX(length_of_stay_days)                    AS max_los

FROM adm
WHERE outcome IS NOT NULL
GROUP BY outcome
ORDER BY total_patients DESC
