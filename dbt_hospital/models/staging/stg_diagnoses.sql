WITH raw AS (
    SELECT * FROM raw.diagnoses
)

SELECT
    diagnosis_id,
    admission_id,
    patient_id,
    icd_code,
    diagnosis_name,
    department,
    diagnosed_at,
    DATE(diagnosed_at)  AS diagnosis_date,
    is_primary,
    severity,

    CASE severity
        WHEN 'Critical' THEN 4
        WHEN 'Severe'   THEN 3
        WHEN 'Moderate' THEN 2
        WHEN 'Mild'     THEN 1
        ELSE 0
    END                 AS severity_score

FROM raw
WHERE diagnosis_id IS NOT NULL
