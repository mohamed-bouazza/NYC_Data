-- Aucune attente nulle, négative ou de plus d'une heure
SELECT id_course, attente_min
FROM {{ ref('fct_courses') }}
WHERE attente_min <= 0 OR attente_min > 60
