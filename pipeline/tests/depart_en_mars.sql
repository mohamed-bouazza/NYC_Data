-- Tous les départs sont en mars 2024 ou mars 2025
SELECT id_course, depart
FROM {{ ref('fct_courses') }}
WHERE month(depart) <> 3 OR year(depart) NOT IN (2024, 2025)
