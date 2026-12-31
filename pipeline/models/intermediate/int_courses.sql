-- 1. Yellow : repérer les annulations et corriger le changement d'heure
WITH taxi AS (
    SELECT
        source, ligne_source, annee, service, code_operateur,
        depart, arrivee, zone_dep, zone_arr, miles_brut, prix_brut, code_paiement,
        CASE
            WHEN depart >= CAST(depart AS DATE)
             AND depart < CAST(depart AS DATE) + INTERVAL 2 HOUR
             AND arrivee >= CAST(depart AS DATE) + INTERVAL 3 HOUR
             AND CAST(depart AS DATE) IN (DATE '2024-03-10', DATE '2025-03-09')
            THEN minutes_brut - 60
            ELSE minutes_brut
        END AS minutes,
        CAST(NULL AS TIMESTAMP) AS demande,
        CAST(NULL AS DOUBLE)    AS prix_base,
        CAST(NULL AS DOUBLE)    AS paie_chauffeur,
        CAST(NULL AS BOOLEAN)   AS wav_demande,
        -- Même trajet : même fournisseur, mêmes heures, même zone de départ, même distance.
        -- La zone d'arrivée n'est pas comparée : elle change parfois entre les deux lignes.
        CASE
            WHEN total_brut < 0 AND count(*) FILTER (total_brut > 0) OVER meme_trajet > 0
            THEN 'Ligne négative d''une annulation'
            WHEN total_brut < 0
            THEN 'Ligne négative isolée'
        END AS motif_annulation,
        total_brut > 0 AND count(*) FILTER (total_brut < 0) OVER meme_montant > 0 AS est_annulee
    FROM {{ ref('stg_yellow') }}
    WINDOW
        meme_trajet AS (PARTITION BY source, code_operateur, depart, arrivee, zone_dep, miles_brut),
        meme_montant AS (PARTITION BY source, code_operateur, depart, arrivee, zone_dep, miles_brut, abs(total_brut))
),

-- 2. HVFHV : mêmes colonnes, pas d'annulation, pas de mode de paiement
appli AS (
    SELECT
        source, ligne_source, annee, service, code_operateur,
        depart, arrivee, zone_dep, zone_arr, miles_brut, prix_brut,
        NULL AS code_paiement,
        minutes_brut AS minutes,
        demande, prix_base, paie_chauffeur, wav_demande,
        CAST(NULL AS VARCHAR) AS motif_annulation,
        false AS est_annulee
    FROM {{ ref('stg_hvfhv') }}
),

-- 3. La fusion
courses AS (
    SELECT * FROM taxi
    UNION ALL
    SELECT * FROM appli
),

-- 4. Règle sur la durée
avec_duree AS (
    SELECT *,
        CASE WHEN minutes > 0 AND minutes <= 360 THEN minutes END AS duree_min
    FROM courses
),

-- 5. Règle sur la distance : vitesse de 80 mph maximum, ou 100 miles sans durée
avec_distance AS (
    SELECT *,
        CASE
            WHEN miles_brut <= 0 THEN NULL
            WHEN duree_min IS NULL AND miles_brut > 100 THEN NULL
            WHEN miles_brut * 60 / duree_min > 80 THEN NULL
            ELSE miles_brut
        END AS miles
    FROM avec_duree
)

-- 6. Résultat
SELECT
    source || '-' || ligne_source AS id_course,
    source, annee, service, code_operateur, depart, arrivee, zone_dep, zone_arr,
    round(duree_min, 4) AS duree_min,
    round(miles * 1.609, 4) AS distance_km,
    round(prix_brut, 2) AS prix_hors_pourboire,
    round(prix_brut, 2) > 0 AND round(prix_brut, 2) <= 1000 AND NOT est_annulee AS prix_valide,
    prix_base,
    paie_chauffeur,
    wav_demande,
    CASE
        WHEN depart > demande AND depart <= demande + INTERVAL 1 HOUR
        THEN round(date_diff('second', demande, depart) / 60.0, 2)
    END AS attente_min,
    code_paiement,
    coalesce(code_paiement = 0, false) AS est_flex_fare,
    est_annulee,
    CASE
        WHEN 264 IN (zone_dep, zone_arr) OR (zone_dep = 265 AND zone_arr = 265) THEN 'Faible'
        WHEN 265 IN (zone_dep, zone_arr) THEN 'Moyen'
        ELSE 'Élevé'
    END AS confiance_geo,
    CASE
        WHEN motif_annulation IS NOT NULL THEN motif_annulation
        WHEN year(depart) <> annee OR month(depart) <> 3 THEN 'Départ hors de mars'
    END AS motif_exclusion
FROM avec_distance