# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie A. Comprendre le besoin et les données

### A1. Utilisateurs cibles et décisions

À New York, les courses des taxis jaunes et celles des applications (Uber, Lyft) sont publiées dans des fichiers séparés, avec des colonnes différentes. On ne peut donc pas les comparer directement. Notre système les réunit dans un seul jeu de données, destiné à trois utilisateurs publics. Ces profils sont un scénario que nous proposons.

| Utilisateur cible | Besoin | Décision à éclairer | Indicateur |
|---|---|---|---|
| Responsable du péage à la MTA (organisme qui gère le métro, les bus et le péage de Manhattan) | Savoir si le péage a changé les déplacements en taxi et en VTC | **D1.** Décider s'il faut ajuster le péage pour les taxis et les applications | Évolution des courses dans la zone du péage, comparée au reste de la ville |
| Responsable des taxis à la TLC (organisme qui régule les taxis et les VTC) | Savoir où les taxis sont peu présents et s'ils sont compétitifs | **D2.** Choisir où soutenir les taxis, et s'il faut revoir leur tarif | Part des taxis, écart de prix à trajet comparable, distance moyenne |
| Responsable des applications à la TLC | Suivre la paie des chauffeurs et l'accès au service | **D3.** Décider s'il faut renforcer les règles sur la paie et sur l'accessibilité | Part du prix non versée au chauffeur, temps d'attente |

D1 et D2 ont besoin des deux sources à la fois, ce qui justifie l'intégration. D3 porte sur les applications seulement. Le système éclaire ces décisions mais ne les prend pas. Il montre les courses réalisées, pas les clients restés sans voiture.

### A2. Cartographie des sources

| Critère | Yellow | HVFHV | Zones |
|---|---|---|---|
| Contenu | Courses des taxis jaunes | Courses Uber et Lyft | Nom et arrondissement de chaque zone |
| Producteur | Fournisseurs des compteurs (Creative Mobile, Curb, Myle, Helix) | Bases des plateformes | TLC |
| Diffuseur | TLC | TLC | TLC |
| Format | Parquet | Parquet | CSV |
| Une ligne = | Une course | Une course | Une zone |
| Période | Mars 2024 et mars 2025 | Mars 2024 et mars 2025 | Liste de référence, sans période |
| Lignes | 3 582 628 et 4 145 257 | 21 280 788 et 20 536 879 | 265 |
| Colonnes | 19 puis 20 | 24 puis 25 | 4 |
| Taille | 60 et 70 Mo | 508 et 502 Mo | 12 Ko |
| Publication | Mensuelle, environ 2 mois de retard | Mensuelle, environ 2 mois de retard | Fréquence non indiquée |
| Date du fichier en ligne | 22/05/2024 et 21/05/2025 | 22/05/2024 et 21/05/2025 | 22/02/2024 |
| Licence | Aucune licence nommée | Aucune licence nommée | Aucune licence nommée |

**Choix de la période.** Comparer le même mois sur deux années limite l'effet des saisons. Mars 2025 vient aussi après le début du péage de Manhattan, le 5 janvier 2025, visible dans la nouvelle colonne `cbd_congestion_fee`.

**Zones d'incertitude**

1. **Licence.** La page de la TLC ne nomme aucune licence et réserve les droits à la Ville de New York. Nous utilisons donc les données dans un cadre pédagogique, en citant la TLC, et nous ne republions pas les fichiers bruts. Un usage commercial demanderait une confirmation de la TLC.
2. **Exactitude.** La TLC publie des données transmises par d'autres et ne garantit pas leur exactitude. Nous les contrôlons en partie B.
3. **Référentiel des zones.** Sa fréquence de mise à jour n'est pas indiquée. Nous utilisons la version téléchargée en décembre 2026.

Sources : [données TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), [dictionnaire Yellow](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf), [dictionnaire HVFHV](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf), [conditions de nyc.gov](https://www.nyc.gov/main/terms-of-use).

### A3. Entités, clés et relations

Le système contient deux types d'entités : la **course** et la **zone**. La course existe sous deux formes, Yellow et HVFHV, car les deux sources n'ont pas les mêmes colonnes.

```mermaid
erDiagram
    ZONE ||--o{ YELLOW : "départ"
    ZONE ||--o{ YELLOW : "arrivée"
    ZONE ||--o{ HVFHV : "départ"
    ZONE ||--o{ HVFHV : "arrivée"
    YELLOW {
        timestamp tpep_pickup_datetime
        timestamp tpep_dropoff_datetime
        int PULocationID FK
        int DOLocationID FK
        double trip_distance
        double total_amount
    }
    HVFHV {
        timestamp pickup_datetime
        timestamp dropoff_datetime
        int PULocationID FK
        int DOLocationID FK
        double trip_miles
        double base_passenger_fare
    }
    ZONE {
        int LocationID PK
        string Borough
        string Zone
        string service_zone
    }
```

| Entité | Clé primaire | Clés étrangères |
|---|---|---|
| YELLOW | Aucune fournie | PULocationID, DOLocationID |
| HVFHV | Aucune fournie | PULocationID, DOLocationID |
| ZONE | LocationID (265 valeurs uniques) | Aucune |

Chaque course est liée deux fois à ZONE : une fois pour le départ, une fois pour l'arrivée. Une zone peut servir à zéro, une ou plusieurs courses. Il n'existe pas de lien direct entre YELLOW et HVFHV : leur point commun est la table ZONE.

Le nom de la zone ne peut pas servir de clé, car il n'y a que 262 noms pour 265 identifiants. « Corona » existe par exemple deux fois (56 et 57). Les fichiers Parquet n'imposent pas les clés étrangères, nous les vérifions en B5.

### A4. Questions analytiques

| N° | Question | Décision | Champs utilisés | Résultat attendu |
|---|---|---|---|---|
| **Q1** | Les courses ont-elles baissé dans la zone du péage de Manhattan plus que dans le reste de la ville ? | D1 | service, année, zones, Flex Fare | Une ligne par service : évolution dans la zone, ailleurs, et différence |
| **Q2** | Où et quand les taxis sont-ils les moins présents face aux applications ? | D2 | service, zone de départ, tranche horaire | Une ligne par secteur, parts entre 0 et 100 % |
| **Q3** | Quelle part du prix de base n'est pas versée au chauffeur, chez Uber et chez Lyft ? | D3 | opérateur, prix de base, paie | 4 lignes : 2 opérateurs × 2 années |
| **Q4** | Qui attend le plus : quels quartiers, et les clients en fauteuil roulant ? | D3 | demande, départ, zone, véhicule accessible | Attentes médianes, entre 0 et 60 minutes |
| **Q5** | Quel est l'écart de prix hors pourboire entre taxi et application, à trajet comparable ? | D2 | service, zones, heure, distance, prix | Une ligne par année : prix moyens et écart |
| **Q6** | Quelle est la distance moyenne par arrondissement de départ et par service ? | D2 | service, distance, arrondissement | Une ligne par arrondissement, en km |

Q1, Q2, Q5 et Q6 croisent Yellow et HVFHV. Q3 et Q4 portent sur HVFHV, car Yellow ne donne ni la paie du chauffeur, ni l'heure de la demande.

**Précisions**

- **Q1.** La zone du péage est celle de `dim_zone` : 37 zones du sud de Manhattan (C5). Une course touche la zone si elle y commence ou s'y termine. Comparer avec le reste de la ville retire l'évolution générale entre les deux années.
- **Q4.** L'attente est le temps entre la demande et le départ.
- **Q5.** Deux trajets sont comparables s'ils ont les mêmes zones, la même heure et la même distance arrondie au mile, avec au moins 30 courses de chaque service.

Les requêtes sont écrites en annexe de cette partie. Elles sont lancées dans `notebooks/03_reponses.ipynb`, sur les tables nettoyées. Les résultats sont présentés en E5.

### A5. Axes d'intégration

| Axe | Notre choix | Justification |
|---|---|---|
| **Données** | Hétérogènes | Yellow et HVFHV n'ont ni les mêmes colonnes, ni les mêmes noms, ni toujours le même sens. Les courses sont en Parquet, les zones en CSV |
| **Temps** | Batch (par lots) | La TLC publie un fichier par mois, avec environ deux mois de retard. Le temps réel n'apporterait rien |
| **Architecture** | Matérialisée | Les données nettoyées sont enregistrées dans une table finale. Les six questions lisent cette même table, donc elles utilisent les mêmes règles de nettoyage |

## Annexe. Requêtes des six questions

**Q1. Effet du péage de Manhattan** (`outputs/reponse_q1_peage.csv`)

```sql
WITH courses AS (
    SELECT
        CASE
            WHEN f.est_flex_fare     THEN 'Taxi Flex Fare'
            WHEN s.service = 'Taxi'  THEN 'Taxi hors Flex Fare'
            ELSE s.operateur
        END AS service,
        d.zone_peage OR a.zone_peage AS touche_zone,
        year(f.depart) AS annee
    FROM fct_courses f
    JOIN dim_service s USING (id_service)
    JOIN dim_zone d ON d.id_zone = f.zone_dep
    JOIN dim_zone a ON a.id_zone = f.zone_arr
    WHERE f.confiance_geo = 'Élevé'
),
volumes AS (
    SELECT
        coalesce(service, 'Total') AS service,
        touche_zone,
        count(*) FILTER (annee = 2024) AS n_2024,
        count(*) FILTER (annee = 2025) AS n_2025
    FROM courses
    GROUP BY GROUPING SETS ((service, touche_zone), (touche_zone))
)
SELECT
    z.service,
    z.n_2024 AS zone_2024,
    z.n_2025 AS zone_2025,
    round(100.0 * z.n_2025 / z.n_2024 - 100, 1) AS evolution_zone_pct,
    round(100.0 * h.n_2025 / h.n_2024 - 100, 1) AS evolution_ailleurs_pct,
    round(100.0 * z.n_2025 / z.n_2024 - 100.0 * h.n_2025 / h.n_2024, 1) AS difference_points
FROM volumes z
JOIN volumes h ON h.service = z.service AND NOT h.touche_zone
WHERE z.touche_zone
ORDER BY z.service = 'Total', z.service
```

**Q2. Part des taxis selon le secteur et le moment** (`outputs/reponse_q2_part_taxi.csv`)

```sql
WITH courses AS (
    SELECT
        CASE
            WHEN f.zone_dep IN (132, 138)      THEN 'JFK et LaGuardia'
            WHEN z.zone_peage                  THEN 'Zone du péage'
            WHEN z.arrondissement = 'Manhattan' THEN 'Reste de Manhattan'
            ELSE z.arrondissement
        END AS secteur,
        f.tranche_horaire,
        CAST(s.service = 'Taxi' AS INTEGER) AS taxi
    FROM fct_courses f
    JOIN dim_service s USING (id_service)
    JOIN dim_zone z ON z.id_zone = f.zone_dep
    WHERE year(f.depart) = 2025 AND f.zone_dep NOT IN (1, 264, 265)
)
SELECT
    secteur,
    count(*) AS courses,
    round(100 * avg(taxi), 1) AS part_taxi_pct,
    round(100 * avg(taxi) FILTER (tranche_horaire = 'Nuit'), 1)            AS nuit,
    round(100 * avg(taxi) FILTER (tranche_horaire = 'Pointe du matin'), 1) AS pointe_matin,
    round(100 * avg(taxi) FILTER (tranche_horaire = 'Journée'), 1)         AS journee,
    round(100 * avg(taxi) FILTER (tranche_horaire = 'Pointe du soir'), 1)  AS pointe_soir,
    round(100 * avg(taxi) FILTER (tranche_horaire = 'Soirée'), 1)          AS soiree
FROM courses
GROUP BY secteur
ORDER BY part_taxi_pct DESC, courses DESC
```

**Q3. Part du prix de base non versée au chauffeur** (`outputs/reponse_q3_part_plateforme.csv`)

```sql
SELECT
    s.operateur,
    year(f.depart) AS annee,
    count(*) AS courses,
    round(avg(f.prix_base), 2)      AS prix_base_moyen,
    round(avg(f.paie_chauffeur), 2) AS paie_moyenne,
    round(100 * (1 - sum(f.paie_chauffeur) / sum(f.prix_base)), 1) AS part_non_versee_pct
FROM fct_courses f
JOIN dim_service s USING (id_service)
WHERE s.service = 'Appli' AND f.prix_base > 0 AND f.paie_chauffeur > 0
GROUP BY ALL
ORDER BY operateur, annee
```

**Q4. Temps d'attente** (`outputs/reponse_q4_attente_fauteuil.csv`)

```sql
SELECT
    s.operateur,
    CASE WHEN f.wav_demande THEN 'Véhicule accessible' ELSE 'Véhicule ordinaire' END AS demande,
    count(f.attente_min) AS courses,
    round(median(f.attente_min), 2) AS attente_mediane,
    round(quantile_cont(f.attente_min, 0.9), 2) AS attente_9_sur_10
FROM fct_courses f
JOIN dim_service s USING (id_service)
WHERE s.service = 'Appli' AND year(f.depart) = 2025
GROUP BY ALL
ORDER BY operateur, demande DESC
```

**Q4. Temps d'attente** (`outputs/reponse_q4_attente_quartiers.csv`)

```sql
SELECT
    z.arrondissement, z.zone,
    count(f.attente_min) AS courses,
    round(median(f.attente_min), 2) AS attente_mediane
FROM fct_courses f
JOIN dim_service s USING (id_service)
JOIN dim_zone z ON z.id_zone = f.zone_dep
WHERE s.service = 'Appli' AND year(f.depart) = 2025 AND f.zone_dep NOT IN (264, 265)
GROUP BY z.id_zone, z.arrondissement, z.zone
HAVING count(f.attente_min) >= 5000
ORDER BY attente_mediane DESC, zone
```

**Q4. Temps d'attente** (`outputs/reponse_q4_attente_arrondissements.csv`)

```sql
SELECT z.arrondissement, count(f.attente_min) AS courses, round(median(f.attente_min), 2) AS attente_mediane
FROM fct_courses f
JOIN dim_service s USING (id_service)
JOIN dim_zone z ON z.id_zone = f.zone_dep
WHERE s.service = 'Appli' AND year(f.depart) = 2025 AND f.zone_dep NOT IN (1, 264, 265)
GROUP BY ALL
ORDER BY attente_mediane
```

**Q5. Écart de prix à trajet comparable** (`outputs/reponse_q5_prix.csv`)

```sql
WITH groupes AS (
    SELECT
        year(f.depart) AS annee, f.zone_dep, f.zone_arr, f.heure,
        round(f.distance_km / 1.609) AS miles_arrondis,
        avg(f.prix_hors_pourboire) FILTER (s.service = 'Taxi')  AS prix_taxi,
        avg(f.prix_hors_pourboire) FILTER (s.service = 'Appli') AS prix_appli
    FROM fct_courses f
    JOIN dim_service s USING (id_service)
    WHERE f.prix_valide AND NOT f.est_flex_fare AND f.confiance_geo = 'Élevé'
      AND f.distance_km >= 0.5 * 1.609
    GROUP BY ALL
    HAVING count(*) FILTER (s.service = 'Taxi') >= 30
       AND count(*) FILTER (s.service = 'Appli') >= 30
)
SELECT
    annee,
    count(*) AS groupes,
    round(avg(prix_taxi), 2)  AS prix_taxi,
    round(avg(prix_appli), 2) AS prix_appli,
    round(avg(prix_appli - prix_taxi), 2) AS ecart,
    round(100 * avg(CAST(prix_appli > prix_taxi AS INTEGER)), 1) AS pct_appli_plus_chere
FROM groupes
GROUP BY annee
ORDER BY annee
```

**Q6. Distance moyenne par arrondissement et par service** (`outputs/reponse_q6_distance.csv`)

```sql
SELECT
    z.arrondissement,
    round(avg(f.distance_km) FILTER (s.service = 'Taxi'), 2)  AS km_taxi,
    round(avg(f.distance_km) FILTER (s.service = 'Appli'), 2) AS km_appli
FROM fct_courses f
JOIN dim_service s USING (id_service)
JOIN dim_zone z ON z.id_zone = f.zone_dep
WHERE year(f.depart) = 2025 AND f.zone_dep NOT IN (1, 264, 265)
GROUP BY ALL
ORDER BY km_appli DESC
```
