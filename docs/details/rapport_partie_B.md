# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie B. Diagnostic et qualité des données

Toutes les mesures portent sur la totalité des quatre fichiers, soit 49 545 552 courses. Aucune donnée n'est corrigée dans cette partie. Les règles de traitement sont définies en partie C. Les scripts sont en annexe.

### Synthèse

- Les colonnes utilisées par nos six questions (dates, zones, distances, prix, paie, demande) n'ont aucune valeur vide.
- HVFHV est presque sans anomalie (0,02 % des courses en 2025). Yellow en a beaucoup plus : 4,04 % en 2024 et 7,69 % en 2025.
- Il n'y a aucun doublon exact, mais Yellow contient 68 686 lignes négatives d'annulation en 2025.
- L'effet le plus fort est sur la distance : 214 distances absurdes et les distances à zéro font passer la moyenne des taxis de 5,37 à 10,59 km en 2025.

### B1. Différences de schéma

**Entre les deux années**

| Contrôle | Yellow 2024 → 2025 | HVFHV 2024 → 2025 |
|---|---|---|
| Nombre de colonnes | 19 → 20 | 24 → 25 |
| Colonnes apparues | `cbd_congestion_fee` | `cbd_congestion_fee` |
| Colonnes disparues | Aucune | Aucune |
| Noms ou casse modifiés | Aucun | Aucun |
| Types modifiés | Aucun | Aucun |

**Entre les deux services, en 2025**

| Contrôle | Résultat |
|---|---|
| Même nom exact | 4 colonnes : `PULocationID`, `DOLocationID`, `congestion_surcharge`, `cbd_congestion_fee` |
| Même nom, casse différente | 1 : `Airport_fee` (Yellow) et `airport_fee` (HVFHV) |
| Autres noms | 15 colonnes Yellow et 20 colonnes HVFHV |
| Types différents sur les noms communs | Aucun |

**Même information, noms différents**

| Information | Yellow | HVFHV | Type |
|---|---|---|---|
| Heure de départ | `tpep_pickup_datetime` | `pickup_datetime` | TIMESTAMP |
| Heure d'arrivée | `tpep_dropoff_datetime` | `dropoff_datetime` | TIMESTAMP |
| Distance | `trip_distance` | `trip_miles` | DOUBLE |
| Prix de base | `fare_amount` | `base_passenger_fare` | DOUBLE |
| Péages | `tolls_amount` | `tolls` | DOUBLE |
| Pourboire | `tip_amount` | `tips` | DOUBLE |
| Durée | Absente, à calculer | `trip_time` (secondes) | BIGINT |
| Total | `total_amount` | Absent, à reconstruire | DOUBLE |
| Passagers | `passenger_count` | Absente | BIGINT |
| Paiement | `payment_type` | Absente | BIGINT |
| Heure de la demande | Absente | `request_datetime` | TIMESTAMP |
| Paie du chauffeur | Absente | `driver_pay` | DOUBLE |

**Codes de paiement (Yellow seulement)**

| Code | Sens | Mars 2024 | Mars 2025 |
|---:|---|---:|---:|
| 0 | Flex Fare | 11,90 % | 22,11 % |
| 1 | Carte | 72,49 % | 65,24 % |
| 2 | Espèces | 13,33 % | 9,79 % |
| 3 | Gratuit | 0,65 % | 0,65 % |
| 4 | Litige | 1,63 % | 2,21 % |
| 5 et 6 | Inconnu, annulé | Absents | Absents |

Les codes sont les mêmes les deux années, mais leur répartition change : la part des Flex Fare a presque doublé. Un schéma identique peut donc cacher des données différentes. De même, deux colonnes au même nom peuvent avoir un sens différent. Le frais d'aéroport concerne seulement les départs en Yellow, mais aussi les arrivées en HVFHV.

### B2. Valeurs manquantes

| Colonne | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| Dates de départ et d'arrivée | 0 % | 0 % | 0 % | 0 % |
| Zones de départ et d'arrivée | 0 % | 0 % | 0 % | 0 % |
| Distance | 0 % | 0 % | 0 % | 0 % |
| Prix de base | 0 % | 0 % | 0 % | 0 % |
| `payment_type` | 0 % | 0 % | N/A | N/A |
| `passenger_count` | 11,90 % | 22,11 % | N/A | N/A |
| `RatecodeID` | 11,90 % | 22,11 % | N/A | N/A |
| `store_and_fwd_flag` | 11,90 % | 22,11 % | N/A | N/A |
| `congestion_surcharge` | 11,90 % | 22,11 % | 0 % | 0 % |
| Frais d'aéroport | 11,90 % | 22,11 % | 0 % | 0 % |
| `cbd_congestion_fee` | N/A | 0 % | N/A | 0 % |
| `originating_base_num` | N/A | N/A | 26,51 % | 29,08 % |
| `on_scene_datetime` | N/A | N/A | 26,51 % | 4,52 % |

N/A = non applicable, la colonne n'existe pas dans ce fichier. Les autres colonnes et la table des zones sont complètes.

**Origine des vides**

- **Yellow.** Les cinq taux sont identiques car les vides sont sur les mêmes lignes : les courses Flex Fare (426 190 en 2024, 916 663 en 2025). Toutes les Flex Fare sont concernées, et aucune autre course.
- **HVFHV.** Presque tous les vides viennent de Lyft. `originating_base_num` y est vide à 99,7 % les deux années. `on_scene_datetime` passe de 99,7 % de vide en 2024 à 15,5 % en 2025.

Ces valeurs ne manquent donc pas au hasard. Les remplacer par une moyenne serait une erreur.

**Valeurs présentes mais peu informatives**

| Valeur | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| `passenger_count` = 0 | 40 372 | 22 715 | N/A | N/A |
| `RatecodeID` = 99 (inconnu) | 37 930 | 43 988 | N/A | N/A |

Les zones 264 et 265 sont traitées en B5.

### B3. Doublons

Les sources ne donnent aucun identifiant de course. Nous utilisons donc trois niveaux, et nous comptons les lignes négatives :

- **Doublon exact :** toutes les colonnes sont identiques.
- **Doublon potentiel :** mêmes heures de départ et d'arrivée, mêmes zones, même distance et même prix de base.
- **Paire d'annulation stricte :** même course, avec un total positif sur une ligne et le même total en négatif sur l'autre.

| Fichier | Total | Exacts | Potentiels | Paires d'annulation |
|---|---:|---:|---:|---:|
| Yellow 2024 | 3 582 628 | 0 (0 %) | 133 (0,0037 %) | 38 391 (1,07 %) |
| Yellow 2025 | 4 145 257 | 0 (0 %) | 380 (0,0092 %) | 60 463 (1,46 %) |
| HVFHV 2024 | 21 280 788 | 0 (0 %) | 0 (0 %) | N/A |
| HVFHV 2025 | 20 536 879 | 0 (0 %) | 0 (0 %) | N/A |

Pour les doublons, l'effectif est le nombre de lignes en trop. Pour les paires, le pourcentage est le nombre de paires divisé par le total des lignes.

Les 133 et 380 doublons potentiels ne sont pas de vrais doublons, car leurs totaux sont différents. Quand on ajoute le total payé à la définition, il n'en reste aucun. Les paires d'annulation viennent toutes du fournisseur Curb (`VendorID` 2), surtout avec le code de paiement 4 (litige).

**Lignes négatives.** Il y en a 44 311 en 2024 et 68 686 en 2025. « Annulation » est notre interprétation, car le dictionnaire n'explique pas les lignes négatives. Presque toutes (112 964 sur 112 997) ont pourtant une ligne positive avec le même fournisseur, les mêmes heures, la même zone de départ et la même distance. Pour 14 110 d'entre elles, la zone d'arrivée ou le montant change : une comparaison stricte les manque.

**Un piège évité.** Faut-il retirer aussi une course annulée quand une autre course part à la même seconde, de la même zone, avec le même fournisseur ? En 2025, 2 880 courses annulées ont une telle voisine. Mais en décalant l'heure d'une seconde, nous en trouvons 2 873 et 2 896 : ce lien est du hasard, ce sont d'autres taxis. Nous gardons donc la course annulée, sans son prix.

**Limites.** Sans identifiant, nous ne pouvons pas prouver que deux lignes très semblables décrivent la même course.

### B4. Courses aberrantes

| Règle | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| R01 Durée nulle ou négative | 1 128 | 22 280 | 2 | 4 |
| R02 Durée de plus de 6 h | 1 927 | 1 373 | 46 | 19 |
| R03 Distance négative | 0 | 0 | 0 | 0 |
| R04 Distance zéro mais payée | 82 807 | 86 204 | 2 954 | 2 183 |
| R05 Distance de plus de 100 miles | 122 | 214 | 1 404 | 1 531 |
| R06 Vitesse de plus de 80 mph | 1 241 | 1 050 | 22 | 13 |
| R07 Départ hors du mois | 23 | 33 | 0 | 0 |
| R08 Prix de base négatif | 58 464 | 208 724 | 1 080 | 382 |
| R09 Prix de base de plus de 1 000 $ | 0 | 5 | 7 | 16 |
| **Au moins une anomalie** | **144 713** | **318 897** | **5 490** | **4 121** |
| **En % des courses** | **4,04 %** | **7,69 %** | **0,03 %** | **0,02 %** |

Une course peut avoir plusieurs anomalies. Elle n'est comptée qu'une fois dans le total.

**Méthode.** Nous avons d'abord cherché ce qui est impossible (R01, R03, R07, R08), puis les colonnes qui se contredisent (R04, R06), et enfin les valeurs très loin du reste (R02, R05, R09). En 2025, 99,9 % des courses Yellow durent moins de 105 minutes et font moins de 29 miles. Les seuils de 6 heures et de 100 miles sont donc loin au-dessus des courses normales.

**Choix du seuil de vitesse.** 99,9 % des courses ont une vitesse moyenne inférieure à 49 mph.

| Seuil | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| 60 mph | 1 435 | 1 256 | 256 | 206 |
| **80 mph (retenu)** | **1 241** | **1 050** | **22** | **13** |
| 100 mph | 1 178 | 961 | 4 | 9 |

À 60 mph, on risque de signaler de vraies courses rapides, surtout chez HVFHV. Au-delà de 80 mph (129 km/h), une moyenne sur tout le trajet n'est plus crédible. Le résultat change peu entre 80 et 100 mph.

**Origine des anomalies en 2025**

- **Durées nulles :** 21 481 sur 22 280 viennent du fournisseur Helix (`VendorID` 7), dont toutes les courses ont une durée de zéro.
- **Prix négatifs :** 140 460 sont des Flex Fare, dont 140 446 avec un total payé positif. Les 68 264 autres ont un total négatif.
- **Longues distances HVFHV :** elles sont probablement de vrais trajets, car très peu de courses HVFHV dépassent 80 mph. Aberrant ne veut donc pas toujours dire faux.

### B5. Intégrité référentielle des zones

| Fichier | Clé absente | Avec 264 (inconnue) | Avec 265 (hors NYC) | Total 264 ou 265 | Taux d'intégrité |
|---|---:|---:|---:|---:|---:|
| Yellow 2024 | 0 | 21 396 | 14 042 | 35 374 (0,99 %) | 100 % |
| Yellow 2025 | 0 | 13 954 | 14 506 | 28 415 (0,69 %) | 100 % |
| HVFHV 2024 | 0 | 0 | 833 493 | 833 493 (3,92 %) | 100 % |
| HVFHV 2025 | 0 | 0 | 908 216 | 908 216 (4,42 %) | 100 % |

Une course compte une fois si son départ ou son arrivée est concerné. Quelques courses Yellow ont les deux codes, donc le total est un peu plus petit que la somme.

L'intégrité technique est parfaite, mais la zone 264 ne donne aucun lieu et la zone 265 dit seulement que la course sort de New York.

### B6. Horodatages

**Format.** Les dates sont en `TIMESTAMP` dans les quatre fichiers, sans fuseau horaire (`isAdjustedToUTC = 0`). Aucune conversion de type n'est nécessaire.

**Fuseau.** Il n'est pas indiqué, mais les données montrent l'heure locale de New York. Le jour du passage à l'heure d'été, l'horloge saute de 2 h à 3 h. À 2 h ce jour-là, Yellow n'a aucun départ et HVFHV en a seulement 79 en 2024 et 85 en 2025. Les deux sources sont donc comparables par heure.

**Effet sur les durées.** Pour une course qui traverse ce saut, « arrivée moins départ » donne 60 minutes de trop.

| Fichier | Date | Courses concernées | Durée calculée | Durée `trip_time` |
|---|---|---:|---:|---:|
| Yellow 2024 | 10 mars 2024 | 1 091 | 78,5 min | N/A |
| Yellow 2025 | 9 mars 2025 | 1 383 | 75,9 min | N/A |
| HVFHV 2024 | 10 mars 2024 | 8 590 | 84,4 min | 24,4 min |
| HVFHV 2025 | 9 mars 2025 | 8 488 | 83,0 min | 23,0 min |

Chez HVFHV, `trip_time` donne la bonne durée. Chez Yellow, il faudra retirer 60 minutes à ces courses.

### B7. Classement des problèmes

| Observés et mesurés | Risques non vérifiés | Cherchés, non trouvés |
|---|---|---|
| Champs vides des Flex Fare : 11,90 % puis 22,11 % (B2) | Pourboires en espèces, non enregistrés | Doublons exacts : 0 (B3) |
| Vides de Lyft : 26,51 % en 2024 (B2) | Nombre de passagers peut-être mal saisi | Distances négatives : 0 (B4) |
| Annulations : 44 311 puis 68 686 lignes négatives (B3) | Exactitude des distances normales | Zones absentes de la table : 0 (B5) |
| Prix négatifs en Yellow : 58 464 puis 208 724 (B4) | Courses manquantes dans les fichiers | Vides dans les dates, zones, distances et prix : 0 (B2) |
| Durées nulles en 2025 : 22 280, surtout Helix (B4) | Raison exacte des vides des Flex Fare | Types différents entre les années : 0 (B1) |
| Distances à zéro mais payées en 2025 : 86 204 (B4) | Sens exact des lignes négatives | |
| Zones 264 et 265 : jusqu'à 4,42 % (B5) | | |
| Changement d'heure : 60 minutes de trop (B6) | | |
| Attentes nulles ou négatives en HVFHV : 178 487 puis 218 175. Plus d'une heure : 3 350 puis 3 112 | | |
| Prix de base ou paie nuls ou négatifs en HVFHV : 5 779 puis 68 569 | | |

### B8. Impact sur les questions analytiques

La première ligne donne le résultat de mars 2025 sans aucun nettoyage. Chaque ligne suivante montre l'écart quand on exclut un seul problème.

| Problème exclu | Q1 évolution taxi, zone du péage | Q2 part taxi à JFK | Q3 part non versée, Uber | Q4 attente moyenne | Q5 écart de prix | Q6 distance taxi |
|---|---:|---:|---:|---:|---:|---:|
| **Aucun (brut)** | +12,73 % | 30,61 % | 28,11 % | 4,70 min | 10,61 $ | 10,59 km |
| Annulations (ligne négative) | −0,49 pt | −1,37 pt | 0,00 | 0,00 | **−0,69** | +0,08 |
| Durée ≤ 0 ou > 6 h | **−0,55 pt** | −0,08 pt | 0,00 | 0,00 | 0,00 | +0,03 |
| Distance 0 ou > 100 miles | +0,02 pt | −0,47 pt | 0,00 | 0,00 | +0,08 | **−5,22** |
| Zone 264 ou 265 | +0,11 pt | **+4,03 pt** | **+0,28 pt** | −0,05 | 0,00 | −0,09 |
| Prix payé ≤ 0 | −0,50 pt | −1,37 pt | 0,00 | 0,00 | −0,60 | +0,08 |
| Attente ≤ 0 ou > 1 h | 0,00 | +0,03 pt | +0,01 pt | **+0,12** | −0,02 | 0,00 |
| Prix de base ou paie ≤ 0 | 0,00 | +0,10 pt | −0,01 pt | 0,00 | +0,12 | 0,00 |
| Départ hors de mars | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| **Résultat si tout est exclu** | +11,78 % | 32,79 % | 28,38 % | 4,77 min | 10,11 $ | 5,29 km |

« pt » = point de pourcentage. En gras, l'effet le plus fort pour chaque question. Q1 compare mars 2024 et mars 2025. Les autres questions portent sur mars 2025.

**Effet caché dans Q1.** Ce ne sont pas les erreurs qui faussent le plus Q1, mais le sens des données. Les taxis progressent de 12 % dans la zone, mais surtout grâce aux Flex Fare, des courses réservées par une application (B2). Nous les séparons donc dans la réponse (E5).

**Conclusion.** Chaque problème touche surtout une question. Q3 et Q4 sont peu sensibles, car HVFHV a peu d'anomalies. Supprimer partout toutes les courses anormales ferait perdre 147 328 courses de taxi en mars 2025, en plus des lignes négatives, alors que beaucoup ont vraiment eu lieu. Nous excluons donc une course seulement là où elle fausse la réponse. Cette règle est appliquée en C4.

## Annexe. Scripts de la partie B

À lancer dans l'ordre, depuis le dossier `notebooks/`. Les résultats sont enregistrés dans `outputs/`.

**Préparation**

```python
import duckdb
import pandas as pd

con = duckdb.connect()
fichiers = {
    "yellow_2024": "../data/raw/yellow_tripdata_2024-03.parquet",
    "yellow_2025": "../data/raw/yellow_tripdata_2025-03.parquet",
    "hvfhv_2024": "../data/raw/fhvhv_tripdata_2024-03.parquet",
    "hvfhv_2025": "../data/raw/fhvhv_tripdata_2025-03.parquet",
    "zones": "../data/raw/taxi_zone_lookup.csv",
}
for nom, chemin in fichiers.items():
    con.sql(f"CREATE OR REPLACE VIEW {nom} AS SELECT * FROM '{chemin}'")

fichiers_courses = ["yellow_2024", "yellow_2025", "hvfhv_2024", "hvfhv_2025"]

def schema(nom):
    return {l[0]: l[1] for l in con.sql(f"DESCRIBE {nom}").fetchall()}
```

**B1. Schémas**

```python
def comparer(a, b):
    ca, cb = schema(a), schema(b)
    print(f"\n{a} -> {b}")
    print("  Ajoutées        :", [c for c in cb if c not in ca])
    print("  Supprimées      :", [c for c in ca if c not in cb])
    print("  Type changé     :", [c for c in ca if c in cb and ca[c] != cb[c]])
    print("  Casse différente:", [(x, y) for x in ca for y in cb if x != y and x.lower() == y.lower()])

comparer("yellow_2024", "yellow_2025")
comparer("hvfhv_2024", "hvfhv_2025")
comparer("yellow_2024", "hvfhv_2024")
comparer("yellow_2025", "hvfhv_2025")

b1_paiement = con.sql("""
SELECT payment_type AS code,
       count(*) FILTER (annee = 2024) AS n_2024,
       count(*) FILTER (annee = 2025) AS n_2025,
       round(100.0 * n_2024 / sum(n_2024) OVER (), 2) AS pct_2024,
       round(100.0 * n_2025 / sum(n_2025) OVER (), 2) AS pct_2025
FROM (SELECT 2024 AS annee, payment_type FROM yellow_2024
      UNION ALL SELECT 2025, payment_type FROM yellow_2025)
GROUP BY code ORDER BY code
""").df()
b1_paiement.to_csv("../outputs/b1_paiement.csv", index=False)
```

**B2. Valeurs manquantes**

```python
def valeurs_manquantes(nom):
    cols = list(schema(nom))
    calculs = ", ".join(f'count(*) - count("{c}")' for c in cols)
    total, *nuls = con.sql(f"SELECT count(*), {calculs} FROM {nom}").fetchall()[0]
    return pd.DataFrame({"fichier": nom, "colonne": cols, "total": total, "nb_null": nuls,
                         "taux_pct": [round(100 * n / total, 2) for n in nuls]})

b2 = pd.concat([valeurs_manquantes(n) for n in fichiers])
b2.to_csv("../outputs/b2_valeurs_manquantes.csv", index=False)
```

**B3. Doublons**

```python
cles = {
    "yellow": "tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID, DOLocationID, trip_distance, fare_amount",
    "hvfhv": "pickup_datetime, dropoff_datetime, PULocationID, DOLocationID, trip_miles, base_passenger_fare",
}

def doublons(nom, colonnes):
    total = con.sql(f"SELECT count(*) FROM {nom}").fetchall()[0][0]
    trop = con.sql(f"""
        SELECT coalesce(sum(n - 1), 0)::BIGINT
        FROM (SELECT count(*) AS n FROM {nom} GROUP BY {colonnes} HAVING count(*) > 1)
    """).fetchall()[0][0]
    return total, trop, round(100 * trop / total, 4)

lignes = []
for nom in fichiers_courses:
    toutes = ", ".join(f'"{c}"' for c in schema(nom))
    lignes.append((nom, "exact", *doublons(nom, toutes)))
    lignes.append((nom, "potentiel", *doublons(nom, cles[nom[:-5]])))
b3 = pd.DataFrame(lignes, columns=["fichier", "definition", "total", "lignes_en_trop", "pct"])
b3.to_csv("../outputs/b3_doublons.csv", index=False)
```

**B3. Annulations, puis test du hasard**

```python
lignes = []
for nom in ("yellow_2024", "yellow_2025"):
    lignes.append([nom, *con.sql(f"""
    WITH t AS (
        SELECT total_amount,
               count(*) FILTER (total_amount > 0) OVER (
                   PARTITION BY tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID, DOLocationID,
                                trip_distance, abs(total_amount)) AS strictes,
               count(*) FILTER (total_amount > 0) OVER (
                   PARTITION BY VendorID, tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID,
                                trip_distance) AS meme_trajet
        FROM {nom})
    SELECT count(*), count(*) FILTER (strictes > 0), count(*) FILTER (meme_trajet > 0), count(*) FILTER (meme_trajet = 0)
    FROM t WHERE total_amount < 0""").fetchall()[0]])
b3_annulations = pd.DataFrame(lignes, columns=["fichier", "lignes_negatives", "paire_stricte", "meme_trajet", "isolees"])
b3_annulations.to_csv("../outputs/b3_annulations.csv", index=False)
b3_annulations

lignes = []
for nom in ("yellow_2024", "yellow_2025"):
    con.sql(f"""
    CREATE OR REPLACE TEMP TABLE positives AS
    SELECT row_number() OVER () AS id, * FROM (
        SELECT VendorID, tpep_pickup_datetime AS depart, PULocationID AS zone, total_amount,
               count(*) FILTER (total_amount < 0) OVER (
                   PARTITION BY VendorID, tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID,
                                trip_distance, abs(total_amount)) > 0 AS annulee
        FROM {nom})
    WHERE total_amount > 0""")
    for decalage in (-5, -1, 0, 1, 5):
        n = con.sql(f"""
        SELECT count(DISTINCT a.id)
        FROM positives a JOIN positives b
          ON b.VendorID = a.VendorID AND b.zone = a.zone AND b.depart = a.depart + INTERVAL ({decalage}) SECOND
        WHERE a.annulee AND NOT b.annulee""").fetchall()[0][0]
        lignes.append([nom, decalage, n])
b3_hasard = pd.DataFrame(lignes, columns=["fichier", "decalage_secondes", "courses_annulees_avec_voisine"])
b3_hasard.to_csv("../outputs/b3_hasard.csv", index=False)
b3_hasard.pivot(index="fichier", columns="decalage_secondes", values="courses_annulees_avec_voisine")
```

**B4. Courses aberrantes**

```python
for nom in fichiers_courses:
    if nom.startswith("yellow"):
        d, a, dist, prix = "tpep_pickup_datetime", "tpep_dropoff_datetime", "trip_distance", "fare_amount"
    else:
        d, a, dist, prix = "pickup_datetime", "dropoff_datetime", "trip_miles", "base_passenger_fare"
    con.sql(f"""
    CREATE OR REPLACE VIEW c_{nom} AS
    SELECT *, CASE WHEN duree_s > 0 THEN miles * 3600 / duree_s END AS mph
    FROM (SELECT {d} AS depart, {a} AS arrivee, {dist} AS miles, {prix} AS prix,
                 date_diff('second', {d}, {a}) AS duree_s
          FROM {nom})""")

regles = {
    "R01 durée nulle ou négative": "duree_s <= 0",
    "R02 durée de plus de 6 h": "duree_s > 6 * 3600",
    "R03 distance négative": "miles < 0",
    "R04 distance zéro mais payée": "miles = 0 AND prix > 0",
    "R05 distance de plus de 100 miles": "miles > 100",
    "R06 vitesse de plus de 80 mph": "mph > 80",
    "R07 départ hors du mois": "depart < '{an}-03-01' OR depart >= '{an}-04-01'",
    "R08 prix négatif": "prix < 0",
    "R09 prix de plus de 1000 $": "prix > 1000",
}

resultats = []
for nom in fichiers_courses:
    r = {k: v.format(an=nom[-4:]) for k, v in regles.items()}
    calculs = ", ".join(f"count(*) FILTER ({v})" for v in r.values())
    au_moins_une = " OR ".join(f"coalesce({v}, false)" for v in r.values())
    total, *n, union = con.sql(
        f"SELECT count(*), {calculs}, count(*) FILTER ({au_moins_une}) FROM c_{nom}").fetchall()[0]
    for regle, nb in zip([*r, "Au moins une anomalie"], [*n, union]):
        resultats.append((nom, regle, nb, round(100 * nb / total, 3)))
b4 = pd.DataFrame(resultats, columns=["fichier", "regle", "nb", "pct"])
b4.to_csv("../outputs/b4_anomalies.csv", index=False)

b4_vitesse = pd.concat([con.sql(f"""
    SELECT '{nom}' AS fichier, round(median(mph), 1) AS mediane,
           round(quantile_cont(mph, 0.999), 1) AS p99_9,
           count(*) FILTER (mph > 60) AS sup_60, count(*) FILTER (mph > 80) AS sup_80,
           count(*) FILTER (mph > 100) AS sup_100
    FROM c_{nom}""").df() for nom in fichiers_courses])
b4_vitesse.to_csv("../outputs/b4_vitesse.csv", index=False)
```

**B5. Zones**

```python
b5 = pd.concat([con.sql(f"""
    SELECT '{nom}' AS fichier, count(*) AS total,
           count(*) FILTER (d.LocationID IS NULL OR a.LocationID IS NULL) AS cle_absente,
           count(*) FILTER (264 IN (PULocationID, DOLocationID)) AS avec_264,
           count(*) FILTER (265 IN (PULocationID, DOLocationID)) AS avec_265,
           count(*) FILTER (PULocationID IN (264, 265) OR DOLocationID IN (264, 265)) AS avec_264_ou_265,
           round(100.0 * avec_264_ou_265 / count(*), 2) AS pct_264_265,
           round(100.0 * (1 - cle_absente / count(*)), 2) AS integrite_pct
    FROM {nom} c
    LEFT JOIN zones d ON d.LocationID = c.PULocationID
    LEFT JOIN zones a ON a.LocationID = c.DOLocationID""").df() for nom in fichiers_courses])
b5.to_csv("../outputs/b5_zones.csv", index=False)
```

**B6. Changement d'heure**

```python
jours = {"2024": "2024-03-10", "2025": "2025-03-09"}
morceaux = []
for nom in fichiers_courses:
    j = jours[nom[-4:]]
    if nom.startswith("yellow"):
        d, a, t = "tpep_pickup_datetime", "tpep_dropoff_datetime", "NULL::BIGINT"
    else:
        d, a, t = "pickup_datetime", "dropoff_datetime", "trip_time"
    morceaux.append(con.sql(f"""
    SELECT '{nom}' AS fichier, count(*) AS courses,
           round(avg(date_diff('second', {d}, {a})) / 60, 1) AS duree_calculee,
           round(avg({t}) / 60, 1) AS duree_trip_time
    FROM {nom}
    WHERE {d} >= '{j} 00:00' AND {d} < '{j} 02:00'
      AND {a} >= '{j} 03:00' AND {a} < '{j} 06:00'""").df())
b6 = pd.concat(morceaux)
b6.to_csv("../outputs/b6_changement_heure.csv", index=False)
```

**B8. Impact sur les questions**

```python
con.sql("""
CREATE OR REPLACE TEMP TABLE peage AS
SELECT PULocationID AS id_zone FROM hvfhv_2025
WHERE PULocationID = DOLocationID GROUP BY PULocationID
HAVING avg((cbd_congestion_fee > 0)::INT) > 0.5""")

morceaux = []
for an in (2024, 2025):
    cbd = "+ cbd_congestion_fee" if an == 2025 else ""
    morceaux.append(f"""
    SELECT {an} AS annee, 'Taxi' AS service, NULL AS operateur, tpep_pickup_datetime AS depart,
           PULocationID AS zone_dep, DOLocationID AS zone_arr, trip_distance AS miles,
           date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0 AS minutes,
           total_amount - tip_amount AS prix,
           total_amount < 0 AS annulation,
           NULL::DOUBLE AS attente, NULL::DOUBLE AS prix_base, NULL::DOUBLE AS paie
    FROM yellow_{an}""")
    morceaux.append(f"""
    SELECT {an}, 'Appli', hvfhs_license_num, pickup_datetime, PULocationID, DOLocationID, trip_miles, trip_time / 60.0,
           base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee {cbd}, false,
           date_diff('second', request_datetime, pickup_datetime) / 60.0, base_passenger_fare, driver_pay
    FROM hvfhv_{an}""")
con.sql("CREATE OR REPLACE TABLE brut AS " + " UNION ALL ".join(morceaux))

problemes = {
    "Annulations (ligne négative)": "annulation",
    "Durée ≤ 0 ou > 6 h": "minutes <= 0 OR minutes > 360",
    "Distance 0 ou > 100 miles": "miles <= 0 OR miles > 100",
    "Zone 264 ou 265": "zone_dep IN (264, 265) OR zone_arr IN (264, 265)",
    "Prix payé ≤ 0": "prix <= 0",
    "Attente ≤ 0 ou > 1 h": "coalesce(attente <= 0 OR attente > 60, false)",
    "Prix de base ou paie ≤ 0": "coalesce(prix_base <= 0 OR paie <= 0, false)",
    "Départ hors de mars": "year(depart) <> annee OR month(depart) <> 3",
}
mesures = {
    "Q1 évolution taxi, zone du péage (%)": """SELECT 100.0 * count(*) FILTER (annee = 2025) / count(*) FILTER (annee = 2024) - 100
        FROM t WHERE service = 'Taxi' AND (zone_dep IN (FROM peage) OR zone_arr IN (FROM peage))""",
    "Q2 part taxi à JFK (%)": "SELECT 100.0 * avg((service = 'Taxi')::INT) FROM t WHERE annee = 2025 AND zone_dep = 132",
    "Q3 part non versée, Uber (%)": "SELECT 100 * (1 - sum(paie) / sum(prix_base)) FROM t WHERE annee = 2025 AND operateur = 'HV0003'",
    "Q4 attente moyenne (min)": "SELECT avg(attente) FROM t WHERE annee = 2025",
    "Q4 attente médiane (min)": "SELECT median(attente) FROM t WHERE annee = 2025",
    "Q5 écart de prix ($)": """SELECT avg(pa - pt) FROM (
        SELECT avg(prix) FILTER (service = 'Taxi') AS pt, avg(prix) FILTER (service = 'Appli') AS pa
        FROM t WHERE annee = 2025 GROUP BY zone_dep, zone_arr, hour(depart), round(miles)
        HAVING count(*) FILTER (service = 'Taxi') >= 30 AND count(*) FILTER (service = 'Appli') >= 30)""",
    "Q6 distance taxi (km)": "SELECT 1.609 * avg(miles) FROM t WHERE annee = 2025 AND service = 'Taxi'",
}

def mesurer(exclusion="false"):
    return [con.sql(f"WITH t AS (SELECT * FROM brut WHERE NOT ({exclusion})) {q}").fetchall()[0][0]
            for q in mesures.values()]

tout = " OR ".join(f"({c})" for c in problemes.values())
b8 = pd.DataFrame([mesurer()] + [mesurer(c) for c in problemes.values()] + [mesurer(tout)],
                  index=["Brut", *problemes, "Tout exclu"], columns=list(mesures))
b8.round(4).to_csv("../outputs/b8_impact.csv")
```
