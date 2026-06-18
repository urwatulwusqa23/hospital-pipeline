WITH raw AS (
    SELECT * FROM raw.admissions
)

SELECT
    admission_id,
    patient_id,
    ward,
    admission_date,
    discharge_date,
    outcome,
    attending_doctor,
    bed_number,
    emergency,
    CASE WHEN emergency THEN 'Emergency' ELSE 'Planned' END AS admission_type,
    notes,

    DATE(admission_date)                    AS admission_day,

    CASE
        WHEN discharge_date IS NOT NULL
        THEN DATE_DIFF('day', admission_date, discharge_date)
        ELSE NULL
    END                                     AS length_of_stay_days,

    CASE
        WHEN outcome = 'Deceased'       THEN 1
        WHEN outcome = 'Recovered'      THEN 2
        WHEN outcome = 'Discharged'     THEN 3
        WHEN outcome = 'Transferred'    THEN 4
        ELSE 5
    END                                     AS outcome_rank

FROM raw
WHERE admission_id IS NOT NULL
  AND patient_id   IS NOT NULL
