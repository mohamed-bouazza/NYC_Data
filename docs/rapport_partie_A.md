# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie A. Comprendre le besoin et les données

### A1. Utilisateurs cibles et décisions

À New York, les courses des taxis jaunes et celles des applications (Uber, Lyft) sont publiées dans des fichiers séparés, avec des colonnes différentes. On ne peut donc pas les comparer directement. Notre système les réunit dans un seul jeu de données, destiné à trois utilisateurs publics. Ces profils sont un scénario que nous proposons.

| Utilisateur cible | Besoin | Décision à éclairer | Indicateur |
|---|---|---|---|
| Responsable des taxis à la TLC (organisme qui régule les taxis et les VTC) | Savoir où et quand les taxis sont peu présents face aux applications | **D1.** Choisir les zones et les heures où encourager les taxis jaunes | Part des taxis dans les courses, par zone et par heure |
| Planificateur à la MTA (organisme qui gère le métro et les bus) | Connaître les trajets les plus fréquents en taxi et en VTC | **D2.** Choisir les liaisons à étudier en priorité pour renforcer les bus | Nombre de courses, durée et distance moyennes |
| Analyste tarifaire à la TLC | Comparer les prix des deux services sur des trajets semblables | **D3.** Décider s'il faut proposer une révision du tarif des taxis | Écart de prix moyen hors pourboire, à trajet comparable |

Ces trois décisions ont besoin des deux sources à la fois, ce qui justifie l'intégration. Le système éclaire ces décisions mais ne les prend pas. Il montre les courses réalisées, pas les clients restés sans voiture, et il ne contient pas le coût des lignes de bus.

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
| **Q1** | Comment évoluent le nombre de courses et la part de chaque service entre mars 2024 et mars 2025 ? | D1 | service, année, date de départ | 4 lignes, les parts font 100 % par année |
| **Q2** | Quelle est la part des taxis à chaque heure de la journée ? | D1 | service, heure de départ | 24 lignes, une par heure |
| **Q3** | Quelle est la part des taxis dans les zones de départ les plus actives ? | D1 | service, zone de départ, nom de zone | 20 lignes, triées par volume |
| **Q4** | Quelles sont les 10 liaisons les plus fréquentes, et leur durée moyenne ? | D2 | zones de départ et d'arrivée, durée | 10 lignes, durée en minutes toujours positive |
| **Q5** | Quel est l'écart de prix hors pourboire entre taxi et application, à trajet comparable ? | D3 | service, zones, heure, distance, prix | 1 ligne : prix moyens, écart, part des groupes où l'application est plus chère |
| **Q6** | Quelle est la distance moyenne par arrondissement de départ et par service ? | D2 | service, distance, arrondissement | Une ligne par arrondissement et par service, en km |

Les six questions utilisent à la fois Yellow et HVFHV. Pour Q5, deux trajets sont comparables s'ils ont les mêmes zones, la même heure et la même distance arrondie au mile, avec au moins 30 courses de chaque service.

**Noms communs utilisés dans les requêtes**

| Nom commun | Yellow | HVFHV |
|---|---|---|
| `depart` | `tpep_pickup_datetime` | `pickup_datetime` |
| `zone_dep`, `zone_arr` | `PULocationID`, `DOLocationID` | `PULocationID`, `DOLocationID` |
| `miles` | `trip_distance` | `trip_miles` |
| `minutes` | Arrivée moins départ | `trip_time / 60` |
| `prix` | `total_amount - tip_amount` | Prix de base + péages + taxes + frais |

**Vue provisoire qui réunit les quatre fichiers**

```python
morceaux = []
for an in (2024, 2025):
    cbd = "+ cbd_congestion_fee" if an == 2025 else ""
    morceaux.append(f"""
    SELECT {an} AS annee, 'Taxi' AS service, tpep_pickup_datetime AS depart,
           PULocationID AS zone_dep, DOLocationID AS zone_arr, trip_distance AS miles,
           date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0 AS minutes,
           total_amount - tip_amount AS prix
    FROM yellow_{an}""")
    morceaux.append(f"""
    SELECT {an}, 'Appli', pickup_datetime, PULocationID, DOLocationID, trip_miles,
           trip_time / 60.0,
           base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee {cbd}
    FROM hvfhv_{an}""")
con.sql("CREATE OR REPLACE VIEW v_courses AS " + " UNION ALL ".join(morceaux))
```

**Requêtes**

**Q1. Volume et part de chaque service, 2024 et 2025**

```sql
SELECT annee, service, count(*) AS courses,
       round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY annee), 1) AS part_pct
FROM v_courses
WHERE year(depart) = annee AND month(depart) = 3
GROUP BY annee, service ORDER BY annee, service
```

**Q2. Part des taxis par heure**

```sql
SELECT hour(depart) AS heure, count(*) AS courses,
       round(100.0 * count(*) FILTER (service = 'Taxi') / count(*), 1) AS part_taxi_pct
FROM v_courses
WHERE annee = 2025 AND year(depart) = 2025 AND month(depart) = 3
GROUP BY heure ORDER BY heure
```

**Q3. Part des taxis dans les 20 zones de départ les plus actives**

```sql
SELECT z.Borough AS arrondissement, z.Zone AS zone, count(*) AS courses,
       round(100.0 * count(*) FILTER (service = 'Taxi') / count(*), 1) AS part_taxi_pct
FROM v_courses c JOIN zones z ON z.LocationID = c.zone_dep
WHERE annee = 2025 AND zone_dep NOT IN (264, 265)
GROUP BY z.LocationID, z.Borough, z.Zone
ORDER BY courses DESC LIMIT 20
```

**Q4. Les 10 liaisons les plus fréquentes et leur durée**

```sql
SELECT d.Zone AS depart_zone, a.Zone AS arrivee_zone, count(*) AS courses,
       round(avg(minutes) FILTER (minutes > 0 AND minutes <= 360), 1) AS duree_moy_min
FROM v_courses c
JOIN zones d ON d.LocationID = c.zone_dep
JOIN zones a ON a.LocationID = c.zone_arr
WHERE annee = 2025 AND zone_dep <> zone_arr
  AND zone_dep NOT IN (264, 265) AND zone_arr NOT IN (264, 265)
GROUP BY c.zone_dep, c.zone_arr, d.Zone, a.Zone
ORDER BY courses DESC LIMIT 10
```

**Q5. Écart de prix à trajet comparable**

```sql
WITH groupes AS (
  SELECT zone_dep, zone_arr, hour(depart) AS heure, round(miles) AS miles_arrondi,
         avg(prix) FILTER (service = 'Taxi')  AS prix_taxi,
         avg(prix) FILTER (service = 'Appli') AS prix_appli
  FROM v_courses
  WHERE annee = 2025 AND prix > 0 AND miles BETWEEN 0.5 AND 100
  GROUP BY ALL
  HAVING count(*) FILTER (service = 'Taxi') >= 30
     AND count(*) FILTER (service = 'Appli') >= 30)
SELECT count(*) AS groupes_compares,
       round(avg(prix_taxi), 2) AS prix_taxi, round(avg(prix_appli), 2) AS prix_appli,
       round(avg(prix_appli - prix_taxi), 2) AS ecart,
       round(100.0 * avg((prix_appli > prix_taxi)::INT), 1) AS pct_appli_plus_chere
FROM groupes
```

**Q6. Distance moyenne par arrondissement de départ et par service**

```sql
SELECT z.Borough AS arrondissement, service, count(*) AS courses,
       round(avg(miles) * 1.609, 2) AS km_moyen
FROM v_courses c JOIN zones z ON z.LocationID = c.zone_dep
WHERE annee = 2025 AND miles > 0 AND miles <= 100 AND zone_dep NOT IN (264, 265)
GROUP BY ALL ORDER BY arrondissement, service
```

Les seuils utilisés (6 heures, 100 miles, 30 courses) sont provisoires. Ils seront justifiés en C4. Les résultats définitifs sont présentés en E5, après nettoyage.

### A5. Axes d'intégration

| Axe | Notre choix | Justification |
|---|---|---|
| **Données** | Hétérogènes | Yellow et HVFHV n'ont ni les mêmes colonnes, ni les mêmes noms, ni toujours le même sens. Les courses sont en Parquet, les zones en CSV |
| **Temps** | Batch (par lots) | La TLC publie un fichier par mois, avec environ deux mois de retard. Le temps réel n'apporterait rien |
| **Architecture** | Matérialisée | Les données nettoyées sont enregistrées dans une table finale. Les six questions lisent cette même table, donc elles utilisent les mêmes règles de nettoyage |

La vue `v_courses` de A4 est encore virtuelle : elle relit les fichiers à chaque requête. Elle sert à l'exploration. Dans le pipeline, elle sera remplacée par la table `fct_courses`.
