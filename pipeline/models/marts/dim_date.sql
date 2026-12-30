WITH jours AS (
    SELECT DISTINCT CAST(depart AS DATE) AS date
    FROM {{ ref('int_courses') }}
    WHERE motif_exclusion IS NULL
)
SELECT
    CAST(strftime(date, '%Y%m%d') AS INTEGER) AS id_date,
    date,
    year(date)  AS annee,
    month(date) AS mois,
    ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'][isodow(date)] AS jour_semaine,
    isodow(date) >= 6 AS est_weekend
FROM jours