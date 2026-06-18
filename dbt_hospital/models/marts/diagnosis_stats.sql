WITH diag AS (
    SELECT * FROM {{ ref('stg_diagnoses') }}
),
adm AS (
    SELECT admission_id, outcome FROM {{ ref('stg_admissions') }}
)

SELECT
    d.icd_code,
    d.diagnosis_name,
    d.department,

    COUNT(*)                                AS total_cases,
    COUNT(DISTINCT d.patient_id)            AS unique_patients,
    ROUND(AVG(d.severity_score), 2)         AS avg_severity_score,

    SUM(CASE WHEN d.severity = 'Critical' THEN 1 ELSE 0 END) AS critical_cases,
    SUM(CASE WHEN d.severity = 'Severe'   THEN 1 ELSE 0 END) AS severe_cases,
    SUM(CASE WHEN d.is_primary            THEN 1 ELSE 0 END) AS primary_diagnosis_count,

    ROUND(
        100.0 * SUM(CASE WHEN a.outcome = 'Deceased' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        1
    )                                       AS mortality_rate_pct

FROM diag d
LEFT JOIN adm a USING (admission_id)
GROUP BY d.icd_code, d.diagnosis_name, d.department
ORDER BY total_cases DESC
