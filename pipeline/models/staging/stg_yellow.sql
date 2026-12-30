{% for an in [2024, 2025] %}
SELECT
    'yellow_{{ an }}'                    AS source,
    file_row_number                      AS ligne_source,
    {{ an }}                             AS annee,
    'Taxi'                               AS service,
    CAST(VendorID AS VARCHAR)            AS code_operateur,
    tpep_pickup_datetime                 AS depart,
    tpep_dropoff_datetime                AS arrivee,
    PULocationID                         AS zone_dep,
    DOLocationID                         AS zone_arr,
    trip_distance                        AS miles_brut,
    date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0 AS minutes_brut,
    total_amount - tip_amount            AS prix_brut,
    total_amount                         AS total_brut,
    payment_type                         AS code_paiement
FROM {{ source('tlc', 'yellow_' ~ an) }}
{% if not loop.last %}UNION ALL{% endif %}
{% endfor %}