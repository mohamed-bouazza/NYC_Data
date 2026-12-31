# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie C. Concevoir la stratégie d'intégration

**Principe général.** Nous gardons la course et nous effaçons seulement la valeur fausse. Une course avec une durée impossible reste une vraie course : elle compte dans le volume, mais pas dans la moyenne des durées.

Les effets chiffrés ont été mesurés en appliquant les règles aux 49 545 552 courses. Ils seront contrôlés sur le pipeline final en E3 et E4.

### C1. Modèle cible

Nous choisissons un **modèle en étoile**, au grain d'**une ligne par course réelle**.

```mermaid
erDiagram
    DIM_DATE ||--o{ FCT_COURSES : "date de départ"
    DIM_SERVICE ||--o{ FCT_COURSES : "service"
    DIM_ZONE ||--o{ FCT_COURSES : "départ"
    DIM_ZONE ||--o{ FCT_COURSES : "arrivée"
    FCT_COURSES {
        varchar id_course PK
        int id_date FK
        int id_service FK
        int zone_dep FK
        int zone_arr FK
        timestamp depart
        timestamp arrivee
        int heure
        varchar tranche_horaire
        double duree_min
        double distance_km
        double vitesse_kmh
        double prix_hors_pourboire
        boolean prix_valide
        double prix_base
        double paie_chauffeur
        double attente_min
        boolean wav_demande
        varchar mode_paiement
        boolean est_flex_fare
        boolean est_annulee
        varchar confiance_geo
    }
    DIM_DATE {
        int id_date PK
        date date
        int annee
        int mois
        varchar jour_semaine
        boolean est_weekend
    }
    DIM_SERVICE {
        int id_service PK
        varchar service
        varchar operateur
    }
    DIM_ZONE {
        int id_zone PK
        varchar zone
        varchar arrondissement
        varchar type_zone
        boolean zone_peage
    }
```

| Modèle étudié | Avantage | Décision |
|---|---|---|
| **Étoile** | Chaque nom de zone est écrit une seule fois. Adaptée au comptage par date, zone et service | **Retenue** |
| Table consolidée unique | Pas de jointure | Écartée : les mêmes noms seraient répétés sur 49 millions de lignes |
| Deux tables séparées par service | Garde toutes les colonnes d'origine | Écartée : ne permet pas de comparer directement les services |

**Justification du grain.** La course est le niveau le plus fin des sources. On peut toujours regrouper les courses par heure ou par zone, mais on ne peut pas retrouver une course à partir d'un total.

**Identifiant.** Les sources n'en donnent pas. Nous en créons un avec le nom du fichier et le numéro de ligne, par exemple `yellow_2025-1204`. Il est stable et permet de retrouver la ligne d'origine.

`dim_zone` est utilisée deux fois : pour le départ et pour l'arrivée.

### C2. Table de mapping

| Champ cible | Yellow 2024 et 2025 | HVFHV 2024 et 2025 |
|---|---|---|
| `id_course` | Fichier + numéro de ligne | Fichier + numéro de ligne |
| `id_service` | « Taxi » + `VendorID` | « Appli » + `hvfhs_license_num` |
| `id_date`, `heure`, `tranche_horaire` | `tpep_pickup_datetime` | `pickup_datetime` |
| `depart` | `tpep_pickup_datetime` | `pickup_datetime` |
| `arrivee` | `tpep_dropoff_datetime` | `dropoff_datetime` |
| `zone_dep` | `PULocationID` | `PULocationID` |
| `zone_arr` | `DOLocationID` | `DOLocationID` |
| `duree_min` | Arrivée moins départ | `trip_time / 60` |
| `distance_km` | `trip_distance × 1,609` | `trip_miles × 1,609` |
| `mode_paiement` | `payment_type` | NULL, la colonne n'existe pas |
| `est_flex_fare` | `payment_type = 0` | Faux |
| `est_annulee` | Même trajet, totaux opposés (B3) | Faux |
| `prix_base` | NULL | `base_passenger_fare` |
| `paie_chauffeur` | NULL, la colonne n'existe pas | `driver_pay` |
| `attente_min` | NULL, la colonne n'existe pas | `pickup_datetime` moins `request_datetime` |
| `wav_demande` | NULL, la colonne n'existe pas | `wav_request_flag = 'Y'` |

**Le prix, seul champ qui change selon l'année**

| Année | Yellow | HVFHV |
|---|---|---|
| 2024 | `total_amount - tip_amount` | `base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee` |
| 2025 | `total_amount - tip_amount` | Même somme `+ cbd_congestion_fee` |

En 2025, la formule de Yellow ne change pas, car `total_amount` contient déjà le péage de Manhattan.

### C3. Harmonisation du sens

Le « montant facturé » n'a pas la même définition dans les deux sources. Yellow donne un total. HVFHV donne un prix avant péages, taxes et frais. Le mode de paiement existe seulement chez Yellow.

**Glossaire des concepts communs**

| Concept | Définition |
|---|---|
| Course | Un trajet réalisé, payé ou non |
| Prix de base | Prix du trajet seul, avant péages, taxes et frais |
| Prix hors pourboire | Tout ce que le client paie, sauf le pourboire |
| Flex Fare | Course en taxi dont le prix est fixé d'avance par une application, sans le compteur |
| Zone | Quartier défini par la TLC, identifié par `LocationID` |

**Table d'équivalence sémantique**

| Composante | Yellow | HVFHV | Comparable ? | Choix |
|---|---|---|---|---|
| Prix de base | `fare_amount`, prix du compteur | `base_passenger_fare`, prix de la plateforme | En partie | Non utilisé seul |
| Péages | `tolls_amount` | `tolls` | Oui | Inclus |
| Taxe de congestion | `congestion_surcharge`, 2,50 $ en général | `congestion_surcharge`, 2,75 $ en général | Oui, montants différents | Incluse |
| Péage de Manhattan 2025 | `cbd_congestion_fee`, 0,75 $ en général | `cbd_congestion_fee`, 1,50 $ en général | Oui, montants différents | Inclus |
| Taxes et frais fixes | `mta_tax`, `improvement_surcharge`, `extra` | `sales_tax`, `bcf` | Non, pas un par un | Inclus dans la somme |
| Frais d'aéroport | Départs seulement | Départs et arrivées | Non, règles différentes | Inclus dans la somme |
| Pourboire | Par carte seulement | Pourboires de l'application | **Non** | **Exclu** |
| Mode de paiement | `payment_type` | Absent | **Non** | Gardé pour les taxis seulement |

**Règle d'harmonisation.** Nous comparons le **prix hors pourboire**. Les taxes ne se comparent pas une par une, mais leur somme répond à la même question : combien paie le client ?

**Attention à `extra`.** Chez le fournisseur `VendorID` 1, `extra` contient déjà les taxes de congestion. Additionner toutes les colonnes les compterait deux fois. Nous partons donc de `total_amount`.

**Cas des Flex Fare.** Leur prix est fixé par l'application avant le départ, sans compteur ([TLC](https://www.nyc.gov/assets/tlc/downloads/pdf/flex_fare_mou.pdf)). Or la décision D2 concerne le tarif du compteur. Nous les excluons donc de Q5, nous les comptons à part dans Q1 et nous les gardons dans Q2 et Q6. Ce choix change peu le résultat : l'écart de prix de mars 2025 est de 10,19 $ avec les Flex Fare et de 10,15 $ sans elles.

### C4. Règles de traitement

Quand il y a deux nombres, le premier correspond à mars 2024 et le second à mars 2025.

| Problème | Règle | Justification | Effet mesuré | Métrique de contrôle |
|---|---|---|---|---|
| Annulations (B3) | Écarter toute ligne négative, même si la zone d'arrivée change. Garder la positive, avec `est_annulee` si le montant est opposé, hors analyse de prix | Le trajet est compté une fois, mais son prix n'est pas fiable | 44 311 et 68 686 lignes écartées | 0 ligne négative, 2 tests sur des cas réels |
| Départ hors de mars (B4) | Écarter | Hors de la période étudiée | 23 et 33 lignes écartées | 100 % des départs en mars |
| Durée ≤ 0 ou > 6 h (B4) | `duree_min` = NULL | La course existe, seule sa durée est fausse | Yellow 3 042 et 23 643. HVFHV 47 et 22 | Durées entre 0 et 360 min |
| Changement d'heure (B6) | Yellow : retirer 60 min. HVFHV : utiliser `trip_time` | L'horloge a sauté d'une heure | Yellow 1 084 et 1 375 courses corrigées | Durée HVFHV égale à `trip_time` |
| Distance ≤ 0 ou vitesse > 80 mph (B4) | `distance_km` = NULL. Sans durée valide, la limite est de 100 miles | Une longue distance à vitesse normale peut être vraie | Yellow 84 581 et 99 795. HVFHV 2 985 et 2 206 | Aucune vitesse > 129 km/h |
| Prix ≤ 0, > 1 000 $ ou annulé (B4) | `prix_valide` = faux | Aucun prix n'est inventé | Yellow 44 158 et 68 504. HVFHV 1 028 et 59 791 | Prix valides entre 0 et 1 000 $ |
| Prix de base négatif des Flex Fare (B4) | Garder, en utilisant le total | Le client a payé un total positif | 140 446 courses gardées en 2025 | Total > 0 |
| Flex Fare (B2) | Garder avec `est_flex_fare`, exclure de Q5 | Prix fixé hors compteur | 426 183 et 916 649 courses marquées | 0 Flex Fare dans Q5 |
| Zones 264 et 265 (B5) | Garder avec un niveau de confiance (C6) | La course est réelle, mais le lieu est flou | Voir C6 | Taux de zones connues |
| Attente ≤ 0 ou > 1 h (B7) | `attente_min` = NULL | Une attente négative est impossible. Au-delà d'une heure, il peut s'agir d'une réservation à l'avance | 181 837 et 221 287 valeurs ignorées | Attentes entre 0 et 60 min |
| Prix de base ou paie ≤ 0 (B7) | Garder la course, l'exclure de Q3 | Le rapport entre paie et prix n'a pas de sens | 5 779 et 68 569 courses exclues de Q3 | Prix de base et paie > 0 dans Q3 |
| Champs vides (B2) | Laisser NULL | Les vides ont une cause précise, une moyenne serait fausse | Aucune valeur inventée | Taux de NULL inchangé |

**Bilan.** 49 432 499 lignes sont gardées sur 49 545 552, soit 99,77 %. Les 113 053 lignes écartées sont enregistrées dans une table de quarantaine, avec leur raison.

**Effet sur les mesures de mars 2025**

| Mesure | Brut | Après les règles |
|---|---:|---:|
| Courses de taxi | 4 145 257 | 4 076 538 |
| Part des taxis à 18 h | 20,65 % | 20,38 % |
| Part des taxis au départ de JFK | 30,61 % | 29,25 % |
| Durée moyenne des taxis | 15,99 min | 15,65 min |
| Distance moyenne des taxis | 10,59 km | 5,36 km |
| Écart de prix à trajet comparable (Q5) | 10,61 $ | 10,15 $ |

**Limites.** Les seuils de 6 heures, 80 mph et 1 000 $ sont nos choix, justifiés en B4. Le seuil d'une heure d'attente est aussi notre choix. Garder la ligne positive d'une annulation suppose que le trajet a eu lieu, ce que la TLC ne documente pas.

### C5. Variables dérivées

| Variable | Formule |
|---|---|
| `duree_min` | Yellow : (arrivée − départ) en minutes, moins 60 si la course traverse le changement d'heure. HVFHV : `trip_time / 60` |
| `distance_km` | Distance en miles × 1,609 |
| `vitesse_kmh` | `distance_km / (duree_min / 60)`, NULL si l'une des deux valeurs est NULL |
| `heure` | `hour(depart)` |
| `tranche_horaire` | Nuit : 0 à 5 h. Pointe du matin : 6 à 9 h. Journée : 10 à 15 h. Pointe du soir : 16 à 19 h. Soirée : 20 à 23 h |
| `jour_semaine` | Nom du jour, à partir de `isodow(date)` |
| `est_weekend` | `isodow(date) >= 6` |
| Arrondissement de départ et d'arrivée | Jointure de `zone_dep` et `zone_arr` avec `dim_zone` |
| `prix_hors_pourboire` | Formules de C2 |
| `confiance_geo` | Règle de C6 |
| `attente_min` | (départ − demande) en minutes, applications seulement |
| `zone_peage` | Vrai si plus de la moitié des courses faites entièrement dans la zone ont payé le péage en 2025 |
| Part non versée au chauffeur | 1 − somme des paies / somme des prix de base |

Exemple : 5 km en 15 minutes donnent 5 / (15 / 60) = 20 km/h.

**Zone du péage.** La TLC ne donne pas la liste des zones concernées. Nous la déduisons des données : 37 zones sont dans le périmètre, toutes dans Manhattan. Les courses qui restent dans une seule zone évitent l'effet des trajets qui entrent ou sortent du périmètre.

### C6. Niveau de confiance géographique

| Niveau | Condition | Justification | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---|---|---:|---:|---:|---:|
| **Élevé** | Départ et arrivée entre 1 et 263 | Les deux quartiers sont connus | 99,02 % | 99,32 % | 96,08 % | 95,58 % |
| **Moyen** | Un seul côté en 265, l'autre connu | On sait que la course entre ou sort de New York | 0,35 % | 0,31 % | 3,92 % | 4,42 % |
| **Faible** | Un 264, ou 265 des deux côtés | Le trajet n'est pas exploitable par quartier | 0,64 % | 0,37 % | 0,00 % | 0,00 % |

**Usage dans les questions**

| Questions | Courses utilisées | Raison |
|---|---|---|
| Q3, Q4 par type de véhicule | Toutes | Elles ne dépendent pas du lieu |
| Q2, Q6, Q4 par quartier | Départ entre 1 et 263 | Elles regardent seulement le départ |
| Q1, Q5 | Niveau Élevé | Elles utilisent le départ et l'arrivée |

Pour Q2 et Q6, nous gardons les courses qui sortent de New York, car leur départ est connu. Les retirer ferait monter la part des taxis à JFK de 29,40 % à 33,36 %.

**Limite.** « Élevé » veut dire que le quartier est connu, pas l'adresse exacte.
