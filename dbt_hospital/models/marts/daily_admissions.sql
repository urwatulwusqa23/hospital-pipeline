WITH adm AS (
    SELECT * FROM {{ ref('stg_admissions') }}
)

SELECT
    admission_day,
    ward,
    COUNT(*)                                        AS total_admissions,
    SUM(CASE WHEN emergency THEN 1 ELSE 0 END)      AS emergency_admissions,
    SUM(CASE WHEN NOT emergency THEN 1 ELSE 0 END)  AS planned_admissions,
    ROUND(AVG(length_of_stay_days), 1)              AS avg_length_of_stay,
    COUNT(DISTINCT patient_id)                      AS unique_patients,
    COUNT(DISTINCT attending_doctor)                AS doctors_on_duty

FROM adm
WHERE admission_day IS NOT NULL
GROUP BY admission_day, ward
ORDER BY admission_day DESC, total_admissions DESC
