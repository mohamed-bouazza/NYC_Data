-- Aucune durée négative, nulle ou de plus de 6 heures
SELECT id_course, duree_min
FROM {{ ref('fct_courses') }}
WHERE duree_min <= 0 OR duree_min > 360
