# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie E. Implémentation et validation

### E1. Exécution et reproductibilité

Le pipeline s'exécute en suivant le README : `uv sync`, `extraire.py`, puis `dbt build`. La commande `dbt build` crée 9 tables et vues, dans l'ordre de leurs dépendances, et lance 21 tests.

Pour comparer deux exécutions, nous calculons une signature sur toutes les valeurs de `fct_courses`. Si une seule valeur change, la signature change.

| Exécution | Date | Durée | Étapes réussies | Lignes de `fct_courses` | Signature |
|---|---|---:|---:|---:|---|
| 1 | 30/12/2026, 23 h 49 | 33,81 s | 30 sur 30 | 49 446 642 | 14566817390022197468 |
| 2 | 30/12/2026, 23 h 55 | 40,34 s | 30 sur 30 | 49 446 642 | 14566817390022197468 |

Les deux signatures sont identiques : les deux exécutions donnent exactement la même table. La durée varie selon la charge de l'ordinateur, pas le résultat.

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
| Contrôle qualité | Implémenté | 21 tests dbt |
| Blocage des résultats si un test échoue | Partiel | dbt signale l'échec, mais la table finale est déjà créée |
| Mise à disposition | Partiel | Notebook et fichiers CSV, sans tableau de bord |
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

Le nettoyage rend les valeurs fiables, mais il en laisse certaines vides. C'est un choix : nous préférons une valeur absente à une valeur fausse.

**Un défaut trouvé par nos tests.** Le test `prix_valide_positif` a échoué au premier lancement : 104 prix égaux à 0 $ étaient marqués valides. La cause est l'erreur de calcul des nombres décimaux. Par exemple, −9,69 + 6,94 + 2,75 donne 0,00000000000000088 au lieu de 0. Nous arrondissons maintenant au centime avant de vérifier.

| | Avant correction | Après correction |
|---|---:|---:|
| Prix à 0 $ marqués valides | 104 | 0 |
| Étapes réussies | 29 sur 30 | 30 sur 30 |

### E5. Réponses aux questions analytiques

| Question | Résultat |
|---|---|
| **Q1** Volume et part de chaque service | La part des taxis passe de 14,3 % à 16,6 %. Ils font 4 084 761 courses en mars 2025, contre 20 536 879 pour les applications |
| **Q2** Part des taxis selon le moment | Minimum à la pointe du matin (12,0 %), maximum à la pointe du soir (19,4 %) |
| **Q3** Part des taxis par zone | JFK est la zone de départ la plus active : 519 837 courses, dont 29,4 % en taxi |
| **Q4** Liaisons les plus fréquentes | Upper East Side South vers North : 31 974 courses, 7,3 minutes en moyenne |
| **Q5** Écart de prix à trajet comparable | L'application coûte 10,15 $ de plus en 2025, contre 6,46 $ en 2024 |
| **Q6** Distance moyenne | Au départ de Manhattan : 3,90 km en taxi et 8,31 km en application |

Q2, Q3, Q4 et Q6 portent sur mars 2025.

**Part des taxis selon le moment de la journée**

| Moment | Courses | Courses par heure | Part des taxis |
|---|---:|---:|---:|
| Nuit (0 h à 5 h 59) | 2 953 193 | 15 877 | 12,8 % |
| Pointe du matin (6 h à 9 h 59) | 4 080 489 | 32 907 | 12,0 % |
| Journée (10 h à 15 h 59) | 6 818 826 | 36 660 | 17,3 % |
| Pointe du soir (16 h à 19 h 59) | 5 552 374 | 44 777 | 19,4 % |
| Soirée (20 h à 23 h 59) | 5 216 758 | 42 071 | 18,4 % |

**Effet du nettoyage sur les réponses, mars 2025**

| Question | Données brutes | Données nettoyées |
|---|---:|---:|
| Q1 Courses de taxi | 4 145 257 | 4 084 761 |
| Q2 Part des taxis à 18 h | 20,65 % | 20,4 % |
| Q3 Part des taxis à JFK | 30,61 % | 29,4 % |
| Q4 Première liaison | JFK vers hors de New York | Upper East Side South vers North |
| Q5 Écart de prix | 10,61 $ | 10,15 $ |
| Q6 Distance moyenne en taxi, toute la ville | 10,59 km | 5,36 km |

**Lecture pour les décisions de A1**

- **D1.** La pointe du matin est le moment à étudier en priorité : la demande est forte et la part des taxis est la plus faible.
- **D2.** LaGuardia et Times Square forment une liaison à étudier, avec plus de 22 000 courses dans chaque sens et 35 à 38 minutes de trajet.
- **D3.** L'écart de prix avec les applications augmente, surtout parce que leur prix monte de 28,62 $ à 32,59 $. Celui des taxis passe de 22,16 $ à 22,44 $.

**Limites.** Ces résultats décrivent deux mois. Ils ne prouvent pas la cause des évolutions observées.
