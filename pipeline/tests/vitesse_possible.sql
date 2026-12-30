-- Aucune vitesse au-dessus de 80 mph (129 km/h)
SELECT id_course, vitesse_kmh
FROM {{ ref('fct_courses') }}
WHERE vitesse_kmh > 129
