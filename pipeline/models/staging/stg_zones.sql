SELECT
    LocationID   AS id_zone,
    Zone         AS zone,
    Borough      AS arrondissement,
    service_zone AS type_zone
FROM read_csv('../data/raw/taxi_zone_lookup.csv')