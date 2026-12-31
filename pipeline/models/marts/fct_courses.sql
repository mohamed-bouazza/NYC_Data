SELECT
    c.id_course,
    CAST(strftime(c.depart, '%Y%m%d') AS INTEGER) AS id_date,
    s.id_service,
    c.zone_dep,
    c.zone_arr,
    c.depart,
    c.arrivee,
    hour(c.depart) AS heure,
    CASE
        WHEN hour(c.depart) < 6  THEN 'Nuit'
        WHEN hour(c.depart) < 10 THEN 'Pointe du matin'
        WHEN hour(c.depart) < 16 THEN 'Journée'
        WHEN hour(c.depart) < 20 THEN 'Pointe du soir'
        ELSE 'Soirée'
    END AS tranche_horaire,
    c.duree_min,
    c.distance_km,
    round(c.distance_km / (c.duree_min / 60), 2) AS vitesse_kmh,
    c.prix_hors_pourboire,
    c.prix_valide,
    c.prix_base,
    c.paie_chauffeur,
    c.attente_min,
    c.wav_demande,
    CASE c.code_paiement
        WHEN 0 THEN 'Flex Fare'
        WHEN 1 THEN 'Carte'
        WHEN 2 THEN 'Espèces'
        WHEN 3 THEN 'Gratuit'
        WHEN 4 THEN 'Litige'
    END AS mode_paiement,
    c.est_flex_fare,
    c.est_annulee,
    c.confiance_geo
FROM {{ ref('int_courses') }} c
JOIN {{ ref('dim_service') }} s
  ON s.service = c.service AND s.code_operateur = c.code_operateur
WHERE c.motif_exclusion IS NULL