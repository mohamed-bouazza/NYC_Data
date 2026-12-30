WITH operateurs AS (
    SELECT DISTINCT service, code_operateur
    FROM {{ ref('int_courses') }}
    WHERE motif_exclusion IS NULL
)
SELECT
    CAST(row_number() OVER (ORDER BY service, code_operateur) AS INTEGER) AS id_service,
    service,
    code_operateur,
    CASE code_operateur
        WHEN 'HV0003' THEN 'Uber'
        WHEN 'HV0005' THEN 'Lyft'
        WHEN '1' THEN 'Creative Mobile'
        WHEN '2' THEN 'Curb'
        WHEN '6' THEN 'Myle'
        WHEN '7' THEN 'Helix'
        ELSE 'Inconnu'
    END AS operateur
FROM operateurs