-- Une zone est dans le périmètre du péage si plus de la moitié
-- des courses faites entièrement à l'intérieur l'ont payé en 2025
WITH peage AS (
    SELECT PULocationID AS id_zone
    FROM {{ source('tlc', 'hvfhv_2025') }}
    WHERE PULocationID = DOLocationID
    GROUP BY PULocationID
    HAVING avg(CAST(cbd_congestion_fee > 0 AS INTEGER)) > 0.5
)
SELECT
    z.*,
    p.id_zone IS NOT NULL AS zone_peage
FROM {{ ref('stg_zones') }} z
LEFT JOIN peage p USING (id_zone)
