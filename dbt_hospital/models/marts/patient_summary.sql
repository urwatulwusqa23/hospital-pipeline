WITH patients AS (
    SELECT * FROM {{ ref('stg_patients') }}
),
admissions AS (
    SELECT * FROM {{ ref('stg_admissions') }}
),
diagnoses AS (
    SELECT * FROM {{ ref('stg_diagnoses') }}
),

patient_admissions AS (
    SELECT
        patient_id,
        COUNT(*)                                           AS total_admissions,
        SUM(CASE WHEN emergency THEN 1 ELSE 0 END)        AS emergency_admissions,
        AVG(length_of_stay_days)                          AS avg_length_of_stay,
        MAX(length_of_stay_days)                          AS max_length_of_stay,
        MIN(admission_date)                               AS first_admission,
        MAX(admission_date)                               AS last_admission,
        MAX(outcome)                                      AS latest_outcome
    FROM admissions
    GROUP BY patient_id
),

patient_diagnoses AS (
    SELECT
        patient_id,
        COUNT(*)                        AS total_diagnoses,
        COUNT(DISTINCT icd_code)        AS unique_conditions,
        MAX(severity_score)             AS max_severity_score
    FROM diagnoses
    GROUP BY patient_id
)

SELECT
    p.patient_id,
    p.full_name,
    p.age_years,
    p.age_group,
    p.gender,
    p.blood_type,
    p.city,
    p.country,
    COALESCE(pa.total_admissions, 0)       AS total_admissions,
    COALESCE(pa.emergency_admissions, 0)   AS emergency_admissions,
    ROUND(pa.avg_length_of_stay, 1)        AS length_of_stay_days,
    pa.max_length_of_stay,
    pa.first_admission,
    pa.last_admission,
    pa.latest_outcome,
    COALESCE(pd.total_diagnoses, 0)        AS total_diagnoses,
    COALESCE(pd.unique_conditions, 0)      AS unique_conditions,
    pd.max_severity_score

FROM patients p
LEFT JOIN patient_admissions pa USING (patient_id)
LEFT JOIN patient_diagnoses  pd USING (patient_id)
