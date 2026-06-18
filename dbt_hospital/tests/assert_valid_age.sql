SELECT *
FROM {{ ref('stg_patients') }}
WHERE age_years < 0
   OR age_years > 130
