{% for an in [2024, 2025] %}
SELECT
    'hvfhv_{{ an }}'                     AS source,
    file_row_number                      AS ligne_source,
    {{ an }}                             AS annee,
    'Appli'                              AS service,
    hvfhs_license_num                    AS code_operateur,
    pickup_datetime                      AS depart,
    dropoff_datetime                     AS arrivee,
    PULocationID                         AS zone_dep,
    DOLocationID                         AS zone_arr,
    trip_miles                           AS miles_brut,
    trip_time / 60.0                     AS minutes_brut,
    base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee
        {% if an == 2025 %}+ cbd_congestion_fee{% endif %} AS prix_brut,
    request_datetime                     AS demande,
    base_passenger_fare                  AS prix_base,
    driver_pay                           AS paie_chauffeur,
    wav_request_flag = 'Y'               AS wav_demande
FROM {{ source('tlc', 'hvfhv_' ~ an) }}
{% if not loop.last %}UNION ALL{% endif %}
{% endfor %}