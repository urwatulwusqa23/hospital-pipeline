WITH raw AS (
    SELECT * FROM raw.patients
)

SELECT
    patient_id,
    TRIM(first_name)                        AS first_name,
    TRIM(last_name)                         AS last_name,
    first_name || ' ' || last_name          AS full_name,
    TRY_CAST(date_of_birth AS DATE)         AS date_of_birth,
    DATE_DIFF('year',
        TRY_CAST(date_of_birth AS DATE),
        CURRENT_DATE
    )                                       AS age_years,
    CASE
        WHEN DATE_DIFF('year',
            TRY_CAST(date_of_birth AS DATE), CURRENT_DATE) < 18  THEN 'Pediatric'
        WHEN DATE_DIFF('year',
            TRY_CAST(date_of_birth AS DATE), CURRENT_DATE) < 65  THEN 'Adult'
        ELSE 'Senior'
    END                                     AS age_group,
    gender,
    blood_type,
    city,
    country,
    created_at

FROM raw
WHERE patient_id IS NOT NULL
