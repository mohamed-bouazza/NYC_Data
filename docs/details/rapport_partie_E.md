# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie E. Implémentation et validation

### E1. Exécution et reproductibilité

Le pipeline s'exécute en suivant le README : `uv sync`, `extraire.py`, puis `dbt build`. La commande `dbt build` crée 9 tables et vues, dans l'ordre de leurs dépendances, et lance 23 tests.

Pour comparer deux exécutions, nous calculons une signature sur toutes les valeurs de `fct_courses`. Si une seule valeur change, la signature change.

| Exécution | Date | Durée | Étapes réussies | Lignes de `fct_courses` | Signature |
|---|---|---:|---:|---:|---|
| 1 | 31/12/2026, 2 h 17 | 78,72 s | 32 sur 32 | 49 446 642 | 9849841022150015511 |
| 2 | 31/12/2026, 13 h 39 | 50,33 s | 32 sur 32 | 49 446 642 | 9849841022150015511 |

Les deux signatures sont identiques : les deux exécutions donnent exactement la même table. La durée varie selon la charge de l'ordinateur, pas le résultat.

**Contrôle sur une autre machine.** Le même pipeline, lancé par Claude dans un environnement Linux de 2 cœurs, donne la même signature en 72,90 s. Les huit fichiers de réponses produits par `03_reponses.ipynb` y sont aussi identiques.

La durée ne comprend pas le téléchargement des données. Les fichiers sources sont contrôlés par leur empreinte SHA-256, enregistrée dans `outputs/manifeste_sources.csv`. Les deux exécutions partent donc exactement des mêmes données.

### E2. Écart entre l'architecture et le prototype

| Composant prévu en D | État | Explication |
|---|---|---|
| Extraction des 5 fichiers | Implémenté | `scripts/extraire.py`, avec contrôle de l'empreinte |
| Stockage brut | Implémenté | Fichiers Parquet et CSV, jamais modifiés |
| Traduction (staging) | Implémenté | 3 vues dbt |
| Nettoyage et fusion (intermediate) | Implémenté | `int_courses` |
| Quarantaine | Implémenté | Lignes écartées, avec leur motif |
| Modèle en étoile (marts) | Implémenté | 1 table de faits et 3 dimensions |
| Contrôle qualité | Implémenté | 23 tests dbt |
| Blocage des résultats si un test échoue | Partiel | dbt signale l'échec, mais la table finale est déjà créée |
| Mise à disposition | Partiel | Notebook `03_reponses.ipynb` et fichiers CSV, sans tableau de bord |
| Catalogue et lignage | Partiel | Descriptions écrites dans dbt, site de documentation non publié |
| Exécution mensuelle automatique | Décrit seulement | Deux mois étudiés, lancement manuel suffisant |

Aucun composant n'est simulé : les traitements portent sur la totalité des fichiers réels.

### E3. Lignes écartées et valeurs corrigées

| Étape | Lignes |
|---|---:|
| Fichiers bruts | 49 545 552 |
| Écartées : ligne négative d'une annulation | 98 854 |
| Écartées : départ hors de mars | 56 |
| **Table finale `fct_courses`** | **49 446 642** |

Soit 99,80 % des lignes conservées. Les 98 910 lignes écartées restent dans la table `quarantaine`.

**Valeurs ignorées dans les courses conservées**

| Règle | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| Durée impossible, mise à NULL | 3 043 | 23 643 | 47 | 22 |
| Distance impossible, mise à NULL | 84 954 | 100 326 | 2 985 | 2 206 |
| Prix non valide | 44 762 | 69 296 | 1 028 | 59 791 |
| Durée corrigée (changement d'heure) | 1 084 | 1 376 | Sans objet | Sans objet |
| Attente nulle, négative ou de plus d'une heure, mise à NULL | Sans objet | Sans objet | 181 837 | 221 287 |
| Prix de base ou paie ≤ 0, exclus de Q3 | Sans objet | Sans objet | 5 779 | 68 569 |

### E4. Qualité avant et après

**Valeurs impossibles, mars 2025, taxis jaunes**

| Contrôle | Avant | Après |
|---|---:|---:|
| Durée nulle, négative ou de plus de 6 h | 23 653 | 0 |
| Vitesse de plus de 80 mph | 1 050 | 0 |
| Lignes négatives d'une annulation | 60 463 | 0 |
| Départs hors de mars | 33 | 0 |

**Part des courses avec une valeur utilisable après nettoyage, mars 2025**

| Valeur | Taxis | Applications |
|---|---:|---:|
| Durée | 99,42 % | 100,00 % |
| Distance | 97,54 % | 99,99 % |
| Prix | 98,30 % | 99,71 % |
| Zones de départ et d'arrivée connues | 99,32 % | 95,58 % |
| Attente | Sans objet | 98,92 % |
| Prix de base et paie | Sans objet | 99,67 % |

Le nettoyage rend les valeurs fiables, mais il en laisse certaines vides. C'est un choix : nous préférons une valeur absente à une valeur fausse.

**Un défaut trouvé par nos tests.** Le test `prix_valide_positif` a échoué au premier lancement : 104 prix égaux à 0 $ étaient marqués valides. La cause est l'erreur de calcul des nombres décimaux. Par exemple, −9,69 + 6,94 + 2,75 donne 0,00000000000000088 au lieu de 0. Nous arrondissons maintenant au centime avant de vérifier.

| | Avant correction | Après correction |
|---|---:|---:|
| Prix à 0 $ marqués valides | 104 | 0 |
| Étapes réussies | 29 sur 30 | 30 sur 30 |

### E5. Réponses aux questions analytiques

| Question | Résultat |
|---|---|
| **Q1** Effet du péage | Uber recule de 13,8 % dans la zone du péage, contre 4,5 % ailleurs. Lyft et les taxis ne montrent pas cette baisse |
| **Q2** Part des taxis | Environ 32 % dans Manhattan, mais moins de 3 % dans les autres arrondissements, hors aéroports |
| **Q3** Part non versée au chauffeur | Uber passe de 24,1 % à 28,1 %. Lyft reste stable, de 21,6 % à 21,7 % |
| **Q4** Temps d'attente | Avec un véhicule accessible, l'attente médiane chez Uber est de 7,80 minutes, contre 3,95 |
| **Q5** Écart de prix à trajet comparable | L'application coûte 10,15 $ de plus en 2025, contre 6,46 $ en 2024 |
| **Q6** Distance moyenne | Au départ de Manhattan : 3,90 km en taxi et 8,31 km en application |

Q2, Q4 et Q6 portent sur mars 2025. Les autres questions comparent mars 2024 et mars 2025.

**Q1. Courses qui touchent la zone du péage**

| Service | Mars 2024 | Mars 2025 | Zone du péage | Ailleurs | Différence |
|---|---:|---:|---:|---:|---:|
| Uber | 5 155 630 | 4 444 600 | −13,8 % | −4,5 % | **−9,2 points** |
| Lyft | 1 880 815 | 1 976 186 | +5,1 % | +6,9 % | −1,8 point |
| Taxi hors Flex Fare | 2 277 185 | 2 327 098 | +2,2 % | +0,9 % | +1,3 point |
| **Total, Flex Fare compris** | 9 645 898 | 9 353 489 | −3,0 % | +0,2 % | **−3,2 points** |

Les Flex Fare passent de 332 268 à 605 605 courses dans la zone. Ce sont des taxis réservés par une application. Sans les séparer, on croirait que les taxis progressent de 12,4 % dans la zone, alors que les courses classiques sont presque stables.

**Q2. Part des taxis selon le secteur et le moment**

| Secteur de départ | Part totale | Nuit | Pointe du matin | Journée | Pointe du soir | Soirée |
|---|---:|---:|---:|---:|---:|---:|
| Reste de Manhattan | 31,7 % | 13,5 % | 27,9 % | 36,3 % | 36,1 % | 29,6 % |
| Zone du péage | 31,6 % | 27,1 % | 25,4 % | 32,2 % | 34,9 % | 33,2 % |
| JFK et LaGuardia | 25,2 % | 20,6 % | 24,5 % | 26,1 % | 27,5 % | 23,7 % |
| Queens, hors aéroports | 2,9 % | 3,7 % | 2,5 % | 2,4 % | 3,0 % | 3,6 % |
| Brooklyn | 2,5 % | 3,4 % | 2,7 % | 1,9 % | 2,4 % | 2,7 % |
| Bronx | 1,2 % | 1,4 % | 1,6 % | 1,0 % | 1,0 % | 1,2 % |
| Staten Island | 0,1 % | 0,2 % | 0,2 % | 0,1 % | 0,1 % | 0,1 % |

**Q3. Prix de base et paie du chauffeur, en moyenne par course**

| Opérateur | Année | Prix de base | Paie du chauffeur | Part non versée |
|---|---|---:|---:|---:|
| Uber | 2024 | 25,80 $ | 19,58 $ | 24,1 % |
| Uber | 2025 | 28,74 $ | 20,66 $ | **28,1 %** |
| Lyft | 2024 | 24,86 $ | 19,50 $ | 21,6 % |
| Lyft | 2025 | 25,16 $ | 19,70 $ | 21,7 % |

Chez Uber, le prix de base monte de 2,94 $, mais la paie de 1,08 $ seulement.

**Q4. Attente en minutes, mars 2025**

| Demande | Courses | Attente médiane | 9 clients sur 10 attendent moins de |
|---|---:|---:|---:|
| Uber, véhicule ordinaire | 14 383 045 | 3,95 | 8,55 |
| **Uber, véhicule accessible** | 39 125 | **7,80** | 14,17 |
| Lyft, véhicule ordinaire | 5 882 702 | 4,30 | 8,42 |
| **Lyft, véhicule accessible** | 10 720 | **5,80** | 11,38 |

L'attente médiane va de 3,77 minutes à Manhattan à 5,08 à Staten Island. Parmi les quartiers de plus de 5 000 courses, Far Rockaway (6,30) et JFK (6,07) sont parmi les plus longs.

**Effet du nettoyage sur les réponses**

| Question | Données brutes | Données nettoyées |
|---|---:|---:|
| Q1 Évolution des taxis dans la zone, Flex Fare compris | +12,7 % | +12,4 % |
| Q2 Part des taxis à JFK | 30,61 % | 29,4 % |
| Q3 Part non versée, Uber 2025 | 28,1 % | 28,1 % |
| Q4 Attente moyenne | 4,70 min | 4,82 min |
| Q5 Écart de prix 2025 | 10,61 $ | 10,15 $ |
| Q6 Distance moyenne en taxi, toute la ville | 10,59 km | 5,36 km |

**Lecture pour les décisions de A1**

- **D1.** Les courses reculent dans la zone du péage plus qu'ailleurs, et ce recul vient d'Uber. Le péage est une explication possible, pas une preuve.
- **D2.** Les taxis sont presque absents hors de Manhattan et des aéroports. Là où les trajets sont comparables, ils coûtent 10,15 $ de moins que l'application : rien ne montre que leur tarif soit trop élevé.
- **D3.** La part non versée augmente chez Uber, pas chez Lyft. Les clients qui demandent un véhicule accessible attendent plus longtemps chez les deux opérateurs.

**Limites**

- Deux mois ne prouvent pas une cause. Le prix d'Uber a aussi augmenté, et mars 2024 compte un vendredi de plus et un lundi de moins que mars 2025.
- La part non versée n'est pas le bénéfice d'Uber : elle peut aussi couvrir d'autres coûts, absents des données.
- Les demandes sans course n'apparaissent pas. L'attente réelle des clients qui ont annulé est donc inconnue.

### E6. Comparaison avec le rapport officiel de la TLC

Nous comparons la table finale au rapport mensuel de la TLC ([source](https://www.nyc.gov/assets/tlc/downloads/csv/data_reports_monthly.csv)), avec ses définitions ([dictionnaire](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_monthly_indicators.pdf)).

| Indicateur | Année | TLC | Notre résultat | Écart |
|---|---|---:|---:|---:|
| Courses par jour, Yellow | 2024 | 114 353 | 114 329 | −0,02 % |
| | 2025 | 132 177 | 131 766 | −0,31 % |
| Courses par jour, HVFHV | 2024 | 686 479 | 686 477 | 0,00 % |
| | 2025 | 662 479 | 662 480 | 0,00 % |
| Recette par jour, Yellow | 2024 | 2 731 140 $ | 2 770 643 $ | +1,45 % |
| | 2025 | 3 092 309 $ | 3 135 338 $ | +1,39 % |
| Durée moyenne, Yellow | 2024 | 15,6 min | 16,0 min | +0,4 min |
| | 2025 | 15,3 min | 15,6 min | +0,3 min |
| Paiement par carte et Flex Fare, Yellow, fichiers bruts | 2024 | 84 % | 84,4 % | +0,4 pt |
| | 2025 | 87 % | 87,3 % | +0,3 pt |

**Le nettoyage rapproche nos chiffres de ceux de la TLC.** Avec les fichiers bruts, Yellow dépasse le chiffre officiel de 1,06 % en 2024 et de 1,17 % en 2025. Écarter les lignes négatives des annulations ramène l'écart à 0,02 % et 0,31 %. C'est une confirmation indépendante de notre règle.

**Ce que l'on apprend sur le paiement.** La TLC divise les courses payées par carte par toutes les courses. Avec la carte seule, nous trouvons 72,5 % et 65,2 %, loin de 84 % et 87 %. En ajoutant les Flex Fare, nous retrouvons ses chiffres. Elle semble donc les compter comme payées par carte.

**Explication des écarts.** La TLC définit la recette comme la somme des tarifs, suppléments, taxes et péages, sans les pourboires par carte, comme notre prix hors pourboire. Son dictionnaire ne décrit aucun filtre. L'écart restant peut venir de courses qu'elle exclut, ou de fichiers corrigés après le rapport.
