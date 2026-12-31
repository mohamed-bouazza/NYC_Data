# Introduction

À New York, les courses des taxis jaunes (Yellow) et celles d'Uber et Lyft (HVFHV, *High Volume For-Hire Vehicles*) sont publiées dans des fichiers séparés. Les colonnes, les règles de prix et la qualité sont différentes. On ne peut donc pas les comparer directement.

Ce projet les réunit dans un seul jeu de données fiable. Il porte sur **mars 2024 et mars 2025**, soit **49 545 552 courses**, toutes traitées, sans échantillon. Entre ces deux dates, le schéma change : la colonne `cbd_congestion_fee` apparaît avec le péage de Manhattan, qui commence le 5 janvier 2025. Comparer le même mois évite de confondre évolution et saison.

**Trois résultats à retenir**

- Le pipeline garde 99,77 % des lignes, passe 25 tests et donne la même table à chaque exécution.
- Le nombre de courses par jour diffère de 0,51 % au maximum des chiffres officiels de la TLC (*Taxi and Limousine Commission*).
- Après le début du péage, Uber recule de 13,8 % dans la zone concernée, contre 4,5 % dans le reste de la ville.

Le code, les données agrégées et les notebooks sont dans le dépôt [github.com/mohamed-bouazza/NYC_Data](https://github.com/mohamed-bouazza/NYC_Data).

# A. Comprendre le besoin et les données

## A1. Utilisateurs cibles et décisions

Ces profils sont un scénario que nous proposons. La MTA gère le métro, les bus et le péage de Manhattan. La TLC régule les taxis et les VTC.

| Utilisateur | Décision à éclairer | Indicateur |
|---|---|---|
| Responsable du péage, MTA | **D1.** Faut-il ajuster le péage pour les taxis et les applications ? | Évolution des courses dans la zone du péage et ailleurs |
| Responsable des taxis, TLC | **D2.** Où soutenir les taxis, et faut-il revoir leur tarif ? | Part des taxis, écart de prix, distance |
| Responsable des applications, TLC | **D3.** Faut-il renforcer les règles sur la paie et l'accessibilité ? | Part non versée au chauffeur, temps d'attente |

D1 et D2 ont besoin des deux sources, ce qui justifie l'intégration. Le système éclaire ces décisions, il ne les prend pas.

## A2. Cartographie des sources

| Critère | Yellow | HVFHV | Zones |
|---|---|---|---|
| Contenu | Taxis jaunes | Uber et Lyft | Quartiers de New York |
| Format | Parquet | Parquet | CSV |
| Lignes, mars 2024 | 3 582 628 | 21 280 788 | 265 |
| Lignes, mars 2025 | 4 145 257 | 20 536 879 | 265 |
| Colonnes | 19 puis 20 | 24 puis 25 | 4 |
| Publication | Mensuelle, environ 2 mois de retard | Mensuelle, environ 2 mois de retard | Non indiquée |
| Version en ligne | 22/05/2024, 21/05/2025 | 22/05/2024, 21/05/2025 | 22/02/2024 |
| Licence | Aucune licence nommée | Aucune licence nommée | Aucune licence nommée |

**Incertitudes.** La page de la TLC [1] ne nomme aucune licence et les droits sont réservés à la Ville de New York [2]. Nous citons la source et ne republions pas les fichiers. La TLC diffuse des données transmises par d'autres et ne garantit pas leur exactitude : nous les contrôlons en partie B.

## A3. Entités, clés et relations

![**Figure 1.** Modèle conceptuel des sources.](schemas/modele_conceptuel.svg)

Les courses n'ont aucun identifiant. Leur seul point commun est la table des zones, dont la clé est `LocationID`. Le nom de la zone ne peut pas servir de clé : il y a 262 noms pour 265 zones. « Corona » existe par exemple deux fois.

## A4. Questions analytiques

| N° | Question | Décision | Champs utilisés | Résultat attendu |
|---|---|---|---|---|
| **Q1** | Les courses ont-elles plus baissé dans la zone du péage qu'ailleurs ? | D1 | service, année, zones | Évolution dans la zone, ailleurs, et différence |
| **Q2** | Où et quand les taxis sont-ils les moins présents ? | D2 | service, zone, tranche horaire | Une part entre 0 et 100 % par secteur |
| **Q3** | Quelle part du prix de base n'est pas versée au chauffeur ? | D3 | opérateur, prix de base, paie | 4 lignes : 2 opérateurs, 2 années |
| **Q4** | Qui attend le plus longtemps ? | D3 | demande, départ, zone, véhicule | Attente médiane entre 0 et 60 min |
| **Q5** | Quel est l'écart de prix à trajet comparable ? | D2 | service, zones, heure, distance, prix | Un écart en dollars par année |
| **Q6** | Quelle est la distance moyenne par service ? | D2 | service, distance, arrondissement | Une ligne par arrondissement, en km |

Q1, Q2, Q5 et Q6 croisent Yellow et HVFHV. Q3 et Q4 portent sur HVFHV, car Yellow ne donne ni la paie du chauffeur, ni l'heure de la demande. Les requêtes SQL sont en annexe 3.

Pour Q5, deux trajets sont comparables s'ils ont les mêmes zones, la même heure et la même distance arrondie au mile, avec au moins 30 courses de chaque service.

## A5. Axes d'intégration

- **Données : hétérogènes.** Yellow et HVFHV n'ont ni les mêmes colonnes, ni les mêmes noms, ni toujours le même sens.
- **Temps : batch.** La TLC publie un fichier par mois. Le temps réel n'apporterait rien.
- **Architecture : matérialisée.** Les six questions lisent la même table nettoyée, donc elles appliquent les mêmes règles.

# B. Diagnostiquer l'hétérogénéité et la qualité

Toutes les mesures portent sur la totalité des fichiers. Les scripts sont dans `notebooks/02_qualite.ipynb`.

## B1. Différences de schéma

| Contrôle | Résultat |
|---|---|
| Colonnes ajoutées entre 2024 et 2025 | `cbd_congestion_fee`, dans les deux sources |
| Colonnes disparues, types ou noms modifiés entre 2024 et 2025 | Aucun |
| Noms identiques entre Yellow et HVFHV en 2025 | 4 : `PULocationID`, `DOLocationID`, `congestion_surcharge`, `cbd_congestion_fee` |
| Même nom, casse différente | `Airport_fee` (Yellow) et `airport_fee` (HVFHV) |
| Même information, noms différents | Par exemple `trip_distance` et `trip_miles`, `tolls_amount` et `tolls` |
| Seulement dans Yellow | `total_amount`, `payment_type`, `passenger_count` |
| Seulement dans HVFHV | `trip_time`, `request_datetime`, `driver_pay` |

**Un schéma identique peut cacher des données différentes.** Les codes de paiement de Yellow ne changent pas, mais leur répartition change :

| Code de paiement (Yellow) | Mars 2024 | Mars 2025 |
|---|---:|---:|
| 0 : Flex Fare, course réservée par une application | 11,90 % | **22,11 %** |
| 1 : Carte | 72,49 % | 65,24 % |
| 2 : Espèces | 13,33 % | 9,79 % |
| 3 et 4 : Gratuit, litige | 2,28 % | 2,86 % |

## B2. Valeurs manquantes

| Colonne clé | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| Dates, zones, distance, prix | 0 % | 0 % | 0 % | 0 % |
| Demande, paie du chauffeur | N/A | N/A | 0 % | 0 % |
| `passenger_count`, `RatecodeID`, `store_and_fwd_flag` | 11,90 % | 22,11 % | N/A | N/A |
| Taxe de congestion, frais d'aéroport | 11,90 % | 22,11 % | 0 % | 0 % |
| `originating_base_num` | N/A | N/A | 26,51 % | 29,08 % |
| `on_scene_datetime` | N/A | N/A | 26,51 % | 4,52 % |

N/A : la colonne n'existe pas. Les vides ont une cause précise. Chez Yellow, ils sont **toujours** sur les courses Flex Fare (426 190 puis 916 663), et jamais ailleurs. Chez HVFHV, presque tous viennent de Lyft. Les remplacer par une moyenne serait donc une erreur.

## B3. Doublons

Sans identifiant fourni, nous utilisons quatre définitions.

| Définition | Yellow 2024 | Yellow 2025 | HVFHV 2024 et 2025 |
|---|---:|---:|---:|
| **Exact** : toutes les colonnes identiques | 0 | 0 | 0 |
| **Potentiel** : mêmes heures, zones, distance et prix de base | 133 (0,004 %) | 380 (0,009 %) | 0 |
| **Paire d'annulation stricte** : tout est identique, totaux opposés | 38 391 (1,07 %) | 60 463 (1,46 %) | N/A |
| **Ligne négative** : total inférieur à 0 | 44 311 (1,24 %) | 68 686 (1,66 %) | N/A |

Les doublons potentiels ont des totaux différents : ce ne sont pas de vrais doublons.

« Annulation » est notre interprétation, car le dictionnaire n'explique pas les lignes négatives. Presque toutes (112 964 sur 112 997) ont pourtant une ligne positive avec le même fournisseur, les mêmes heures, la même zone de départ et la même distance. Pour 14 110 d'entre elles, la zone d'arrivée ou le montant change : une comparaison stricte les manque.

**Un piège évité.** Faut-il retirer aussi une course annulée quand une autre course part à la même seconde, de la même zone, avec le même fournisseur ? En 2025, 2 880 courses annulées ont une telle voisine. Mais en décalant l'heure d'une seconde, nous en trouvons 2 873 et 2 896 : ce lien est du hasard, ce sont d'autres taxis. Nous gardons donc la course annulée, sans son prix.

## B4. Courses aberrantes

| Motif | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| Durée nulle ou négative | 1 128 | 22 280 | 2 | 4 |
| Durée de plus de 6 h | 1 927 | 1 373 | 46 | 19 |
| Distance nulle mais course payée | 82 807 | 86 204 | 2 954 | 2 183 |
| Distance de plus de 100 miles | 122 | 214 | 1 404 | 1 531 |
| Vitesse de plus de 80 mph (129 km/h) | 1 241 | 1 050 | 22 | 13 |
| Départ hors du mois | 23 | 33 | 0 | 0 |
| Prix de base négatif | 58 464 | 208 724 | 1 080 | 382 |
| Prix de base de plus de 1 000 $ | 0 | 5 | 7 | 16 |
| **Courses avec au moins une anomalie** | **4,04 %** | **7,69 %** | **0,03 %** | **0,02 %** |

**Seuils.** 99,9 % des courses ont une vitesse moyenne inférieure à 49 mph. Passer de 80 à 100 mph change peu le résultat (1 050 contre 961 en 2025), alors que 60 mph signalerait aussi de vraies courses rapides. De même, 99,9 % des courses Yellow durent moins de 105 minutes et font moins de 29 miles : les seuils de 6 heures et 100 miles sont donc très larges.

**Origine.** En 2025, 21 481 des 22 280 durées nulles viennent d'un seul fournisseur, Helix, dont toutes les courses ont une durée de zéro.

## B5. Zones inconnues

Aucune course ne référence une zone absente de la table : l'intégrité technique est de 100 %. Mais la zone 264 veut dire « inconnue » et la zone 265 « hors de New York ».

| | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| Courses avec 264 ou 265 | 35 374 (0,99 %) | 28 415 (0,69 %) | 833 493 (3,92 %) | 908 216 (4,42 %) |

## B6. Horodatages

Les quatre fichiers utilisent le type `TIMESTAMP`, sans fuseau. Les données montrent l'heure locale de New York : le jour du passage à l'heure d'été, Yellow n'a aucun départ entre 2 h et 3 h. Les deux sources sont donc comparables par heure.

Ce jour-là, « arrivée moins départ » donne **60 minutes de trop** aux courses qui traversent le changement : 1 091 courses Yellow en 2024 et 1 383 en 2025. Chez HVFHV, `trip_time` donne la bonne durée (23,0 min au lieu de 83,0 en 2025).

## B7. Classement des problèmes

| Observés et mesurés | Risques non vérifiés | Cherchés, non trouvés |
|---|---|---|
| Vides des Flex Fare : 22,11 % en 2025 | Pourboires en espèces, non enregistrés | Doublons exacts |
| Annulations : 68 686 lignes négatives en 2025 | Nombre de passagers mal saisi | Distances négatives |
| Distances nulles mais payées : 86 204 en 2025 | Courses absentes des fichiers | Zones absentes de la table |
| Attentes nulles, négatives ou de plus d'une heure : 221 287 en 2025 | Sens exact des lignes négatives | Vides dans les dates, zones, distances et prix |
| Prix de base ou paie nuls ou négatifs : 68 569 en 2025 | Raison des vides des Flex Fare | Types différents entre les années |
| Heure d'été : 60 minutes de trop | | |

## B8. Impact sur les questions

La première ligne donne le résultat brut. Les suivantes donnent l'écart quand on exclut un seul problème. Q1 : évolution des taxis dans la zone du péage. Q2 : part des taxis à JFK. Q3 : part non versée chez Uber. Q4 : attente moyenne. Q5 : écart de prix. Q6 : distance moyenne en taxi.

| Problème exclu | Q1 taxis | Q2 JFK | Q3 Uber | Q4 attente | Q5 prix | Q6 distance |
|---|---:|---:|---:|---:|---:|---:|
| **Résultat brut** | +12,73 % | 30,61 % | 28,11 % | 4,70 min | 10,61 $ | 10,59 km |
| Annulations | −0,49 pt | −1,37 pt | 0,00 | 0,00 | **−0,69** | +0,08 |
| Durée ≤ 0 ou > 6 h | **−0,55 pt** | −0,08 pt | 0,00 | 0,00 | 0,00 | +0,03 |
| Distance 0 ou > 100 miles | +0,02 pt | −0,47 pt | 0,00 | 0,00 | +0,08 | **−5,22** |
| Zone 264 ou 265 | +0,11 pt | **+4,03 pt** | **+0,28 pt** | −0,05 | 0,00 | −0,09 |
| Prix payé ≤ 0 | −0,50 pt | −1,37 pt | 0,00 | 0,00 | −0,60 | +0,08 |
| Attente ≤ 0 ou > 1 h | 0,00 | +0,03 pt | +0,01 pt | **+0,12** | −0,02 | 0,00 |
| Prix de base ou paie ≤ 0 | 0,00 | +0,10 pt | −0,01 pt | 0,00 | +0,12 | 0,00 |

« pt » : point de pourcentage. En gras : l'effet le plus fort pour chaque question. Le départ hors de mars n'a aucun effet visible.

**Conclusion.** Chaque problème touche surtout une question. Les distances fausses doublent la moyenne de Q6, mais ne changent rien à Q3. Supprimer partout les courses anormales ferait perdre 147 328 courses de taxi en 2025, en plus des lignes négatives. Nous excluons donc une course seulement là où elle fausse la réponse.

# C. Concevoir la stratégie d'intégration

**Principe.** Nous gardons la course et nous effaçons seulement la valeur fausse. Une course avec une durée impossible compte dans le volume, mais pas dans la moyenne des durées.

## C1. Modèle cible

![**Figure 2.** Modèle en étoile. Une ligne de la table de faits est une course réelle.](schemas/modele_etoile.svg)

| Modèle étudié | Décision |
|---|---|
| **Étoile** | **Retenue.** Chaque nom de zone est écrit une seule fois, et le comptage par date, zone et service est direct |
| Table unique | Écartée : les mêmes noms seraient répétés sur 49 millions de lignes |
| Une table par service | Écartée : elle ne permet pas de comparer directement les services |

**Grain.** La course est le niveau le plus fin des sources. On peut toujours regrouper des courses, mais on ne peut pas retrouver une course à partir d'un total. L'identifiant est le nom du fichier suivi du numéro de ligne, par exemple `yellow_2025-1204`.

## C2. Table de mapping

| Champ cible | Yellow | HVFHV |
|---|---|---|
| `id_service` | « Taxi » + `VendorID` | « Appli » + `hvfhs_license_num` |
| `depart`, `arrivee` | `tpep_pickup_datetime`, `tpep_dropoff_datetime` | `pickup_datetime`, `dropoff_datetime` |
| `zone_dep`, `zone_arr` | `PULocationID`, `DOLocationID` | `PULocationID`, `DOLocationID` |
| `duree_min` | arrivée − départ | `trip_time` / 60 |
| `distance_km` | `trip_distance` × 1,609 | `trip_miles` × 1,609 |
| `prix_hors_pourboire`, 2024 | `total_amount` − `tip_amount` | `base_passenger_fare` + `tolls` + `bcf` + `sales_tax` + `congestion_surcharge` + `airport_fee` |
| `prix_hors_pourboire`, 2025 | Formule inchangée | Même somme + `cbd_congestion_fee` |
| `mode_paiement` | `payment_type` | Vide, la colonne n'existe pas |
| `prix_base`, `paie_chauffeur` | Vides | `base_passenger_fare`, `driver_pay` |
| `attente_min` | Vide | `pickup_datetime` − `request_datetime` |

Le prix de HVFHV est le seul champ dont la formule change entre les deux années.

## C3. Harmonisation du sens

Le « montant facturé » n'a pas la même définition : Yellow donne un total, HVFHV un prix avant péages, taxes et frais.

**Glossaire.** *Prix de base* : le trajet seul, avant péages, taxes et frais. *Prix hors pourboire* : tout ce que le client paie, sauf le pourboire. *Flex Fare* : course en taxi dont le prix est fixé d'avance par une application, sans compteur [3].

| Composante | Yellow | HVFHV | Comparable ? |
|---|---|---|---|
| Prix de base | Calculé par le compteur | Fixé par la plateforme | En partie |
| Péages, taxe de congestion, péage de Manhattan | Oui | Oui | Oui |
| Autres taxes et frais | `mta_tax`, `extra`... | `sales_tax`, `bcf` | Seulement en somme |
| Frais d'aéroport | Départs seulement | Départs et arrivées | Non, règles différentes |
| Pourboire | Par carte seulement | Pourboires de l'application | **Non, exclu** |

**Règle d'harmonisation.** Nous comparons le **prix hors pourboire**. Les taxes ne se comparent pas une par une, mais leur somme répond à la même question : combien paie le client ? Pour Yellow, nous partons du total, car chez un fournisseur (`VendorID` 1), `extra` contient déjà les taxes de congestion. Additionner les colonnes les compterait deux fois.

## C4. Règles de traitement

Quand il y a deux nombres, le premier correspond à 2024 et le second à 2025.

| Problème | Règle | Justification | Effet | Contrôle |
|---|---|---|---|---|
| Annulations | Écarter la ligne négative, même si la zone d'arrivée change. Garder la positive, sans son prix si le montant est opposé | Le trajet est compté une fois | 44 311 et 68 686 lignes | 0 ligne négative, 2 tests sur des cas réels |
| Départ hors de mars | Écarter | Hors période | 23 et 33 lignes | 100 % en mars |
| Durée ≤ 0 ou > 6 h | Durée vide | Seule la durée est fausse | Yellow 3 042 et 23 643 | Entre 0 et 360 min |
| Heure d'été | Yellow : retirer 60 min | L'horloge a sauté | 1 084 et 1 375 courses | Durée positive |
| Distance ≤ 0 ou vitesse > 80 mph | Distance vide | Une longue distance peut être vraie | Yellow 84 581 et 99 795 | Vitesse ≤ 129 km/h |
| Prix ≤ 0, > 1 000 $ ou annulé | Prix non valide | Aucun prix n'est inventé | Yellow 44 158 et 68 504, HVFHV 1 028 et 59 791 | Entre 0 et 1 000 $ |
| Attente ≤ 0 ou > 1 h | Attente vide | Départ avant la demande, ou réservation à l'avance | 181 837 et 221 287 | Entre 0 et 60 min |
| Prix de base ou paie ≤ 0 | Exclure de Q3 | Le rapport n'a pas de sens | 5 779 et 68 569 | > 0 dans Q3 |
| Flex Fare | Garder et marquer, exclure de Q5 | Prix fixé hors compteur | 426 183 et 916 649 | 0 dans Q5 |
| Champs vides | Laisser vides | Une moyenne serait fausse | 0 valeur inventée | Taux inchangé |

## C5. Variables dérivées

| Variable | Formule |
|---|---|
| `vitesse_kmh` | `distance_km` / (`duree_min` / 60). Exemple : 5 km en 15 min = 20 km/h |
| `tranche_horaire` | Nuit 0-5 h, pointe du matin 6-9 h, journée 10-15 h, pointe du soir 16-19 h, soirée 20-23 h |
| `est_weekend` | Samedi ou dimanche |
| Arrondissement | Jointure de la zone avec `dim_zone` |
| `attente_min` | (départ − demande) en minutes |
| `zone_peage` | Vrai si plus de la moitié des courses faites entièrement dans la zone ont payé le péage en 2025 |

**Zone du péage.** Les fichiers ne donnent pas la liste des zones concernées. Nous la déduisons des données : 37 zones de Manhattan. La séparation est nette. La zone retenue la plus basse est à 94,9 % de courses payantes, et la zone écartée la plus haute à 49,0 %.

## C6. Confiance géographique

| Niveau | Condition | Yellow 2025 | HVFHV 2025 | Usage |
|---|---|---:|---:|---|
| **Élevé** | Départ et arrivée entre 1 et 263 | 99,32 % | 95,58 % | Toutes les questions |
| **Moyen** | Un seul côté en 265 | 0,31 % | 4,42 % | Questions sur le départ seulement |
| **Faible** | Un 264, ou deux 265 | 0,37 % | 0,00 % | Volume total seulement |

« Élevé » veut dire que le quartier est connu, pas l'adresse. Q1 et Q5 utilisent le niveau élevé. Q2 et Q6 utilisent les départs connus.

# D. Choisir l'architecture

## D1. Approche retenue

| Approche | Limite dans notre cas | Décision |
|---|---|---|
| **ELT dans DuckDB, avec dbt** | Prend 6,7 Go de disque | **Retenue** : le brut est conservé, une règle se corrige sans tout télécharger |
| ETL | Une erreur de règle oblige à reprendre l'extraction | Écartée |
| Entrepôt cloud | Coût et compte à gérer, pour 1,1 Go de fichiers | Écartée |
| Lakehouse | Trop complexe pour deux mois et un seul poste | Écartée, à revoir en G4 |
| **Virtualisation** | Tout le nettoyage est recalculé à chaque requête | Écartée, comparée par la mesure en G1 |

**L'intérêt de l'ELT en pratique.** Un test a montré que 104 prix à 0 $ étaient marqués valides (E4). Nous avons corrigé une ligne de SQL et relancé le pipeline, sans nouvelle extraction.

## D2. Batch ou streaming

Nous choisissons le **batch mensuel**. La TLC publie un fichier par mois, avec environ deux mois de retard : le temps réel est impossible avec cette source. Les décisions de A1 se prennent sur plusieurs mois, donc quelques jours de latence sont acceptables. Enfin, un traitement complet dure 50 à 79 secondes sur un ordinateur personnel, avec des outils gratuits. Le streaming ajouterait un coût de maintenance sans information plus récente.

## D3. Flux complet

![**Figure 3.** Architecture du pipeline.](schemas/architecture.svg)

- **Ingestion.** `extraire.py` télécharge les cinq fichiers. Il s'arrête avec un message clair si une adresse, un format ou une empreinte change.
- **Staging.** Trois vues donnent les mêmes noms de colonnes aux deux sources, sans copier les données.
- **Intermediate.** `int_courses` réunit les courses et applique les règles de C4. Les lignes écartées vont dans `quarantaine`, avec leur motif.
- **Marts.** Le modèle en étoile sert à toutes les réponses.
- **Contrôle.** 23 tests vérifient les tables : clés, relations et règles métier. 2 tests vérifient la règle des annulations sur des exemples réels.

## D4. Grille de compromis

| Critère | Notre solution | Évaluation |
|---|---|---|
| **Coût** | Outils gratuits, un seul ordinateur | Fort |
| **Complexité** | SQL et une commande principale, `dbt build` | Fort |
| **Performance** | 0,15 à 1,31 s par requête testée (G1) | Fort |
| **Évolutivité** | Limitée au disque et à la mémoire d'un poste | Limite acceptée |
| **Fraîcheur** | Mensuelle, comme la source | Suffisante |
| **Maintenabilité** | Une étape par fichier, tests, code dans Git | Fort |

## D5. Gouvernance et lignage

**Documentation.** `manifeste_sources.csv` décrit les sources (taille, version, date, empreinte). Les fichiers `.yml` de dbt décrivent les tables, et `dbt docs generate` produit le catalogue et le graphe de lignage. Le vocabulaire commun est en C3. **Responsable de la donnée et du pipeline :** Mohamed Bouazza. **Producteur :** la TLC.

**Exemple de lignage : le prix de la course `yellow_2025-1204`**

| Étape | Valeur |
|---|---|
| Fichier brut, ligne 1204 | `total_amount` = 20,41 $ et `tip_amount` = 1,86 $ |
| `stg_yellow` | 20,41 − 1,86 = 18,55 $ |
| `int_courses` | Arrondi au centime, valide car entre 0 et 1 000 $ |
| `fct_courses` | `prix_hors_pourboire` = **18,55 $** |

# E. Réaliser et valider le pipeline

## E1. Exécution et reproductibilité

Le pipeline s'exécute de bout en bout en suivant seulement le README. Pour comparer deux exécutions, nous calculons une signature sur toutes les valeurs de `fct_courses`. Si une seule valeur change, la signature change.

| Exécution | Durée | Étapes | Lignes | Signature |
|---|---:|---:|---:|---|
| 1. Projet d'origine | 68,79 s | 34 sur 34 | 49 432 499 | 14597001106171797340 |
| 2. Clone neuf du dépôt | 63,70 s | 34 sur 34 | 49 432 499 | 14597001106171797340 |
| 3. Clone neuf, deuxième fois | 70,58 s | 34 sur 34 | 49 432 499 | 14597001106171797340 |

Ces exécutions du 31/12/2026 sont faites sous Linux, et les trois tables sont identiques. La version précédente du pipeline, lancée aussi sous Windows (50 et 79 s), donnait la même signature sur les deux systèmes. Le test depuis un clone neuf a révélé un défaut : le dossier de la base n'était pas créé. Il est corrigé dans `extraire.py`. Les fichiers de réponses du clone sont aussi identiques.

## E2. Écart entre l'architecture et le prototype

Aucun composant n'est simulé.

| Composant | État | Explication |
|---|---|---|
| Extraction, stockage brut, staging, nettoyage, étoile | Implémenté | Sur la totalité des fichiers réels |
| Quarantaine | Implémenté | 113 053 lignes avec leur motif |
| Contrôle qualité | Implémenté | 25 tests dbt |
| Blocage si un test final échoue | Partiel | dbt signale l'échec, mais la table est déjà créée |
| Mise à disposition | Partiel | Notebooks et fichiers CSV, sans tableau de bord |
| Catalogue | Partiel | Descriptions dans dbt, site non publié |
| Exécution mensuelle automatique | Décrit seulement | Inutile pour deux mois fixes |

## E3. Lignes écartées et valeurs corrigées

| Étape | Lignes |
|---|---:|
| Fichiers bruts | 49 545 552 |
| Écartées : ligne négative d'une annulation | 112 964 |
| Écartées : ligne négative isolée | 33 |
| Écartées : départ hors de mars | 56 |
| **Table finale** | **49 432 499 (99,77 %)** |

Les valeurs effacées dans les courses gardées sont détaillées en C4 : durées, distances, prix et attentes. En plus, 2 459 durées de Yellow sont corrigées du changement d'heure.

## E4. Qualité avant et après

**Définitions.** *Complétude* : part des courses dont la durée, la distance et le prix sont renseignés et non écartés. *Unicité* : part des lignes sans annulation ni identifiant répété. *Validité* : part des courses sans durée, distance ou date impossible. *Cohérence tarifaire* : part des courses avec un prix hors pourboire entre 0 et 1 000 $ et non annulé, recalculé avec la formule de C2 pour chaque service. *Intégrité référentielle* : part des zones présentes dans la table.

| Métrique (avant → après) | Yellow 2024 | Yellow 2025 | HVFHV 2024 | HVFHV 2025 |
|---|---:|---:|---:|---:|
| Complétude | 100 → 96,42 % | 100 → 95,44 % | 100 → 99,98 % | 100 → 99,70 % |
| Unicité | 97,54 → **100 %** | 96,71 → **100 %** | 100 → 100 % | 100 → 100 % |
| Validité | 97,47 → **100 %** | 96,92 → **100 %** | 99,99 → **100 %** | 99,99 → **100 %** |
| Cohérence tarifaire | 97,53 → 98,75 % | 96,69 → 98,32 % | 100 → 100 % | 99,71 → 99,71 % |
| Intégrité référentielle | 100 → 100 % | 100 → 100 % | 100 → 100 % | 100 → 100 % |

Après le pipeline, une valeur impossible devient vide. La validité atteint donc 100 %, mais la complétude baisse un peu. C'est un choix : **nous préférons une valeur absente à une valeur fausse.**

**Un défaut trouvé par nos tests.** 104 prix égaux à 0 $ étaient marqués valides, à cause des nombres décimaux : −9,69 + 6,94 + 2,75 donne 0,00000000000000088 au lieu de 0. Nous arrondissons maintenant au centime avant de vérifier.

## E5. Réponses aux questions analytiques

**Q1. Le péage de Manhattan.** Une course touche la zone si elle y commence ou s'y termine.

![**Figure 4.** Évolution du nombre de courses entre mars 2024 et mars 2025.](figures/q1_peage.svg)

L'évolution d'Uber est plus basse de 9,2 points dans la zone que dans le reste de la ville. Pour Lyft, elle est plus basse de 1,8 point. Pour les taxis classiques, elle est plus haute de 1,3 point. Tous services réunis, l'écart est de −3,2 points.

**Un piège évité.** Tous taxis confondus, la hausse dans la zone est de 12,3 %. Mais elle vient surtout des Flex Fare, qui passent de 332 265 à 605 597 courses. Sans eux, elle n'est que de 2,1 %.

**Q2. La présence des taxis, mars 2025.** Part des taxis dans les départs :

| Secteur de départ | Total | Nuit | Pointe du matin | Journée | Pointe du soir | Soirée |
|---|---:|---:|---:|---:|---:|---:|
| Zone du péage | 31,6 % | 27,1 % | 25,4 % | 32,1 % | 34,9 % | 33,1 % |
| Reste de Manhattan | 31,6 % | 13,5 % | 27,9 % | 36,3 % | 36,1 % | 29,6 % |
| JFK et LaGuardia | 25,1 % | 20,5 % | 24,4 % | 26,0 % | 27,5 % | 23,6 % |
| Queens, hors aéroports | 2,9 % | 3,6 % | 2,5 % | 2,4 % | 3,0 % | 3,6 % |
| Brooklyn | 2,5 % | 3,4 % | 2,7 % | 1,9 % | 2,4 % | 2,7 % |
| Bronx | 1,2 % | 1,4 % | 1,6 % | 1,0 % | 1,0 % | 1,2 % |
| Staten Island | 0,1 % | 0,2 % | 0,2 % | 0,1 % | 0,1 % | 0,1 % |

Les taxis jaunes sont presque absents hors de Manhattan et des aéroports. Les taxis verts ne sont pas dans notre périmètre.

**Q3 et Q4. La paie et l'attente**

![**Figure 5.** Part du prix de base non versée au chauffeur, et attente selon le véhicule demandé.](figures/q3_q4.svg)

Chez Uber, le prix de base moyen monte de 2,94 $ (25,80 $ à 28,74 $), mais la paie de 1,08 $ seulement (19,58 $ à 20,66 $). Un client qui demande un véhicule accessible en fauteuil roulant attend environ deux fois plus longtemps chez Uber. L'attente médiane va de 3,77 min à Manhattan à 5,08 min à Staten Island.

**Q5 et Q6. Le prix et la distance**

| | Mars 2024 | Mars 2025 |
|---|---:|---:|
| Prix moyen en taxi, trajets comparables | 22,16 $ | 22,43 $ |
| Prix moyen en application, trajets comparables | 28,63 $ | 32,58 $ |
| **Q5. Écart** | **6,46 $** | **10,15 $** |

En mars 2025, l'application est plus chère dans 99,8 % des 18 941 groupes comparés. **Q6 :** au départ de Manhattan, un trajet fait en moyenne 3,90 km en taxi et 8,31 km en application. Dans le Queens, où se trouvent les deux aéroports, c'est l'inverse : 18,13 km et 10,29 km.

**Lecture pour les décisions**

- **D1.** Les courses reculent plus dans la zone du péage qu'ailleurs, et ce recul vient d'Uber. Le péage est une explication possible, pas une preuve.
- **D2.** Les taxis jaunes sont presque absents de quatre arrondissements sur cinq, hors aéroports. À trajet comparable, ils sont moins chers : rien ne montre que leur tarif soit trop élevé.
- **D3.** La part non versée augmente chez Uber, pas chez Lyft. L'accès en fauteuil roulant reste plus lent chez les deux opérateurs.

**Limites.** Deux mois ne prouvent pas une cause. Mars 2024 compte un vendredi de plus et un lundi de moins que mars 2025. La part non versée n'est pas un bénéfice : elle peut couvrir d'autres coûts. Les clients qui ont annulé ne sont pas dans les fichiers.

## E6. Comparaison avec le rapport officiel de la TLC

Nous comparons la table finale au rapport mensuel de la TLC [4], avec ses définitions [5].

| Indicateur | Année | TLC | Notre résultat | Écart |
|---|---|---:|---:|---:|
| Courses par jour, Yellow | 2024 | 114 353 | 114 139 | −0,19 % |
| | 2025 | 132 177 | 131 501 | −0,51 % |
| Courses par jour, HVFHV | 2024 | 686 479 | 686 477 | 0,00 % |
| | 2025 | 662 479 | 662 480 | 0,00 % |
| Recette par jour, Yellow | 2024 | 2 731 140 $ | 2 766 322 $ | +1,29 % |
| | 2025 | 3 092 309 $ | 3 129 100 $ | +1,19 % |
| Durée moyenne, Yellow | 2024 | 15,6 min | 16,0 min | +0,4 min |
| | 2025 | 15,3 min | 15,7 min | +0,4 min |
| Paiement par carte et Flex Fare, Yellow, fichiers bruts | 2024 | 84 % | 84,4 % | +0,4 pt |
| | 2025 | 87 % | 87,3 % | +0,3 pt |

**Le nettoyage réduit l'écart et change son sens.** Avec les fichiers bruts, Yellow dépasse le chiffre officiel de 1,06 % en 2024 et de 1,17 % en 2025. Sans les lignes négatives, il est inférieur de 0,19 % et 0,51 %. Une règle moins complète, qui garde les annulations dont la zone d'arrivée est différente, serait plus proche (−0,02 % et −0,31 %), mais elle compterait deux fois la même course. La TLC n'explique pas comment elle compte ces lignes : cette comparaison contrôle l'ordre de grandeur, elle ne prouve pas notre règle.

**Ce que l'on apprend sur le paiement.** La TLC divise les courses payées par carte par toutes les courses. Avec la carte seule, nous trouvons 72,5 % et 65,2 %, loin de 84 % et 87 %. En ajoutant les Flex Fare, nous retrouvons ses chiffres. Elle semble donc les compter comme payées par carte.

**Explication des écarts.** La TLC définit la recette comme la somme des tarifs, suppléments, taxes et péages, sans les pourboires par carte, comme notre prix hors pourboire. Son dictionnaire ne décrit aucun filtre. L'écart restant peut venir de courses qu'elle exclut, ou de fichiers corrigés après le rapport.

# F. Intelligence artificielle appliquée à l'intégration

## F1. Où l'IA peut aider

| Étape | Usage possible | Décision |
|---|---|---|
| **Alignement des schémas** | Trouver les colonnes de même sens | **Réalisé** |
| Détection d'anomalies | Repérer des courses inhabituelles | Non retenu : nos règles trouvent déjà les valeurs impossibles, et une course rare n'est pas forcément fausse |
| Imputation | Deviner les valeurs manquantes | Non retenu : une valeur absente vaut mieux qu'une valeur inventée |
| Documentation | Décrire les colonnes | Utilisé, avec relecture (F7) |

## Synthèse IA (F2 à F7)

### F2. Fiche technique

**Tâche.** Trouver quelle colonne Yellow correspond à quelle colonne HVFHV, avec les schémas de 2025 : **500 paires** (20 × 25).

**Modèle.** `all-MiniLM-L6-v2` [6], déjà entraîné, version `1110a243fdf4`, avec sentence-transformers 6.3.0. Chaque colonne est décrite par une phrase en anglais (`ia/descriptions.csv`). Le modèle transforme la phrase en 384 nombres, et la similarité cosinus compare deux phrases.

**Décision.** Un lien est proposé si chaque colonne est la préférée de l'autre (*choix mutuel*). Cette règle n'a aucun seuil à régler. Il n'y a ni entraînement, ni prompt, ni tirage au hasard, donc pas de graine nécessaire.

**Base de référence.** La même règle, appliquée à la ressemblance des noms, lettre par lettre.

### F3. Vérité terrain

Les 500 paires possibles sont annotées, donc sans tirage. Deux personnes les ont jugées séparément, avant de voir les réponses de l'IA. Elles sont d'accord sur 498 paires : **kappa de Cohen = 0,90**.

Les deux désaccords sont les pourboires et les frais d'aéroport. La règle finale est stricte : deux colonnes sont reliées si leur **définition est la même**. La réponse est donc « non » aux deux, et les données le confirment. En mars 2025, un pourboire est enregistré dans 93,7 % des courses en taxi payées par carte, et dans 0,05 % de celles payées en espèces. Pour une arrivée à JFK ou LaGuardia, les frais sont présents dans 0,8 % des courses en taxi et 97,6 % en application. Cette règle a aussi fait retirer `fare_amount` avec `base_passenger_fare`, reliés au départ par les deux annotateurs. Ce retrait a été proposé après un premier essai de l'IA et il l'avantage : nous donnons donc aussi le score du corrigé large. Enfin, la table C2 était connue avant l'annotation. Le corrigé strict contient **8 liens**, et le corrigé large 11.

### F4. Performances

| Méthode | Proposés | Corrects | Précision | Rappel | F1 | Exactitude | F1, règle large |
|---|---:|---:|---:|---:|---:|---:|---:|
| Toujours « non » | 0 | 0 | 0 % | 0 % | 0 % | 98,4 % | 0 % |
| Noms | 12 | 7 | 58,3 % | 87,5 % | 70,0 % | 98,8 % | 69,6 % |
| **IA** | 13 | **8** | **61,5 %** | **100 %** | **76,2 %** | **99,0 %** | **75,0 %** |

L'exactitude est trompeuse : répondre toujours « non » donne 98,4 % sans rien trouver. Nous utilisons donc le F1. L'IA est devant, mais d'**un seul lien** : elle relie `trip_distance` à `trip_miles`, alors que la méthode des noms choisit `trip_time`. Avec 8 liens, nous ne pouvons pas conclure qu'elle est meilleure en général.

### F5. Cas d'échec

| Faux lien proposé | Score | Explication probable |
|---|---:|---|
| `Airport_fee` et `airport_fee` | 0,91 | Phrases presque identiques : « départs » et « départs et arrivées » ne sont pas distingués |
| `payment_type` et `shared_request_flag` | 0,63 | Les deux phrases parlent du passager et de son trajet |
| `passenger_count` et `shared_match_flag` | 0,53 | « Passenger » et « vehicle » sont dans les deux phrases |
| `VendorID` et `dispatching_base_num` | 0,48 | Les deux phrases parlent d'un acteur lié à la course |
| `store_and_fwd_flag` et `on_scene_datetime` | 0,44 | Aucun sens commun, c'est le choix le moins mauvais |

Les quatre dernières colonnes Yellow n'ont pas d'équivalent : le choix mutuel reconnaît mal les colonnes sans partenaire. Un seuil ne réglerait rien, car des faux liens (0,63) ont un meilleur score que de vrais liens (0,58 pour les horaires).

### F6. Risques et contrôles

| Risque | Observation | Contrôle |
|---|---|---|
| Faux positifs | 5 propositions sur 13 | Un humain valide chaque lien avant usage |
| Faux négatifs | 0 (strict), 2 (large) | Relire les colonnes sans lien |
| Biais | 3 des 8 liens ont la même phrase des deux côtés, donc trop faciles | Descriptions figées après l'évaluation |
| Opacité | Le modèle n'explique pas ses choix | F5 donne des interprétations |
| Hallucination | Le modèle choisit dans une liste fermée | Sans objet |
| Coût, reproductibilité | 91 Mo, gratuit, version fixée | Même résultat sous Windows et Linux |
| Liens par calcul | La durée et le prix total ne sont pas trouvés | Définis à la main en C2 |

**Validation humaine obligatoire** avant d'ajouter un lien au pipeline, et à chaque nouvelle colonne de la TLC.

### F7. Déclaration d'usage de l'IA générative

| Outil | Usage | Vérification effectuée |
|---|---|---|
| Claude Code (Claude Opus 5.6) | Écriture du code : SQL, tests, scripts, notebooks. Descriptions des 45 colonnes (F2) | 25 tests, exécutions répétées avec la même signature, descriptions relues |
| Claude Code | Recherche dans les données, mesures et contrôles | Scripts et résultats fournis dans le dépôt |
| Claude Code | Rédaction et mise en page du rapport, graphiques et schémas | Chiffres comparés aux fichiers de `outputs/` |

L'étudiant a dirigé le projet : il a choisi la période, les questions et la logique des règles, et il a pris les décisions. Les annotations sont humaines.

# G. Discussion, éthique et passage à l'échelle

## G1. Bilan du choix d'architecture

Nous comparons nos tables à l'alternative écartée en D1 : les mêmes modèles, créés comme des vues recalculées à chaque requête.

| Requête | Tables | Vues | Rapport |
|---|---:|---:|---:|
| Volume par service et par année | 0,15 s | 5,68 s | 39 fois |
| Part des taxis par heure | 0,15 s | 10,80 s | 72 fois |
| Prix médian par service | 1,31 s | 19,58 s | 15 fois |
| Dix liaisons les plus fréquentes | 0,33 s | 6,60 s | 20 fois |

Durées médianes après une première lecture, sur une machine Linux de 2 cœurs et 7 Go de mémoire (`scripts/comparer_virtuel.py`).

- **Qualité :** les résultats sont identiques pour les quatre requêtes.
- **Coût :** 6,7 Go de disque en plus, et 50 à 79 secondes de construction. Les vues ne coûtent presque rien.
- **Complexité :** il faut relancer `dbt build` après un changement, alors que les vues sont toujours à jour.

**Conclusion.** Nous échangeons de l'espace disque contre des réponses 15 à 72 fois plus rapides. Les vues resteraient intéressantes pour quelques requêtes isolées.

## G2. Risque de ré-identification

Les fichiers ne contiennent aucun nom. Mais une personne qui connaît le quartier et l'heure de départ d'un voisin peut retrouver sa course, si elle est presque seule. Elle apprend alors sa destination et le prix payé.

| Zone de départ × zone d'arrivée × heure | Avec la date | Heure de la journée seulement |
|---|---:|---:|
| Combinaisons observées | 15 040 939 | 1 027 529 |
| **Combinaisons de moins de 5 courses** | **12 294 772 (81,7 %)** | **451 895 (44,0 %)** |
| Courses concernées | 19 928 652 (40,3 %) | 899 266 (1,8 %) |

La version avec la date mesure le vrai risque, car un proche connaît souvent le jour. **Oui, des trajets peuvent être ré-identifiés avec une information extérieure.**

## G3. Minimisation et licence

![**Figure 6.** Part des courses seules dans leur groupe, selon la précision conservée.](figures/g3_precision.svg)

| Mesure de diffusion | Justification |
|---|---|
| **Publier des résultats agrégés** | La table détaillée reste sur notre ordinateur |
| **Remplacer l'heure exacte par une tranche horaire** | Les courses seules passent de 85,6 % à 0,13 % |
| **Masquer les groupes de moins de 5 courses** | Un petit groupe peut révéler un trajet |
| **Ne pas diffuser la colonne `id_course`** | Elle permet de revenir à la ligne d'origine |

**Exception.** Quelques courses isolées servent d'exemples dans ce rapport et dans les notebooks. Elles sont déjà publiques, et nous n'y ajoutons aucune information extérieure.

**Conformité.** Aucune licence n'est nommée et les droits sont réservés (A2). Nous citons la TLC, nous restons dans un cadre pédagogique et nous ne republions pas les fichiers. Un usage commercial demanderait son accord. Ces données étant déjà publiques, nos mesures évitent d'augmenter le risque, elles ne le suppriment pas.

## G4. Limites et évolutions

**Échantillonnage.** Nous n'en avons pas utilisé. Il n'y a donc aucune erreur d'échantillonnage sur ces deux mois. Les vraies limites sont ailleurs :

- **Période.** Deux mois de mars ne disent rien des autres saisons, ni des causes.
- **Un seul ordinateur.** Le volume est limité par le disque et la mémoire.
- **Lancement manuel.** Un test final en échec signale l'erreur, mais ne bloque pas la table.
- **IA.** L'évaluation porte sur 8 liens, c'est peu.

| Évolution | Ce qu'elle change |
|---|---|
| **1. Chargement incrémental** | Ajoute un mois sans recalculer les anciens, avec des fichiers rangés par année et par mois |
| **2. Orchestration** (Airflow, par exemple) | Télécharge, teste et alerte chaque mois. Une colonne inconnue bloque la suite jusqu'à une validation humaine |
| **3. Calcul distribué** (Spark ou Databricks) | Répartit le calcul sur plusieurs machines |

**Ordre de grandeur.** Notre périmètre contient environ 25 millions de lignes par mois. Sept ans feraient environ 2 milliards de lignes. C'est une estimation, car le volume change d'un mois à l'autre.

# Conclusion

Ce projet montre qu'intégrer deux sources demande plus que renommer des colonnes. Le même mot, « prix » ou « frais d'aéroport », peut cacher des règles différentes. Le travail le plus utile a été de comprendre ce sens, puis de mesurer l'effet de chaque règle.

Le résultat est vérifiable : 25 tests, une signature identique à chaque exécution, et un écart de 0,51 % au maximum avec les courses par jour publiées par la TLC. Il a aussi changé une réponse. Sans séparer les Flex Fare, nous aurions conclu à tort à une forte hausse des taxis dans la zone du péage.

L'IA a aidé à proposer des liens entre colonnes, mais 5 de ses 13 propositions étaient fausses. Elle est utile pour proposer, pas pour décider.

# Références

[1] NYC TLC, *Trip Record Data*. [nyc.gov/site/tlc/about/tlc-trip-record-data.page](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Dictionnaires des données : [Yellow](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf), [HVFHV](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf).

[2] Ville de New York, *Terms of Use*. [nyc.gov/main/terms-of-use](https://www.nyc.gov/main/terms-of-use).

[3] NYC TLC, *Flex Fare Memorandum of Understanding*. [nyc.gov/assets/tlc/downloads/pdf/flex_fare_mou.pdf](https://www.nyc.gov/assets/tlc/downloads/pdf/flex_fare_mou.pdf).

[4] NYC TLC, *Monthly Data Reports*, lignes 2024-03 et 2025-03. [nyc.gov/assets/tlc/downloads/csv/data_reports_monthly.csv](https://www.nyc.gov/assets/tlc/downloads/csv/data_reports_monthly.csv).

[5] NYC TLC, *Data Dictionary, Monthly Indicators*. [nyc.gov/assets/tlc/downloads/pdf/data_dictionary_monthly_indicators.pdf](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_monthly_indicators.pdf).

[6] Sentence Transformers, *all-MiniLM-L6-v2*. [huggingface.co/sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2).

# Annexe 1. Gestion de projet

## Répartition des contributions

| Personne | Contribution |
|---|---|
| **Mohamed Bouazza** | Direction du projet, choix de la période et des questions, décisions sur les règles, création et exécution du pipeline, annotation, validation des correspondances, contrôle des résultats |
| Seconde annotatrice, hors projet | Annotation indépendante des 500 paires (F3) |

L'aide de l'IA générative est déclarée en F7.

## Journal de bord

Le projet a été réalisé en une semaine, celle du 28 décembre 2026.

| Date | Travail réalisé | Résultat |
|---|---|---|
| 28/12 | Création du projet, téléchargement des cinq fichiers | Environnement et données brutes |
| 29/12 | Exploration, cadrage du besoin, mesures de qualité | Parties A et B |
| 30/12 | Modèle cible, règles, pipeline dbt, premiers tests | Partie C, 30 étapes réussies, correction des 104 prix à 0 $ |
| 31/12 | Alignement par IA, annotation, nouvelles questions, contrôle avec la TLC, test depuis un clone neuf. Règle des annulations complétée après comparaison avec le projet d'un autre étudiant | Parties D à G, 34 étapes réussies, dépôt publié |

# Annexe 2. Extraits de code

**Règle sur les annulations** (`int_courses.sql`)

```sql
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
)
```

**Règles sur la durée et la distance** (`int_courses.sql`)

```sql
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
```

**Confiance géographique et motif d'exclusion** (`int_courses.sql`)

```sql
    CASE
        WHEN 264 IN (zone_dep, zone_arr) OR (zone_dep = 265 AND zone_arr = 265) THEN 'Faible'
        WHEN 265 IN (zone_dep, zone_arr) THEN 'Moyen'
        ELSE 'Élevé'
    END AS confiance_geo,
    CASE
        WHEN motif_annulation IS NOT NULL THEN motif_annulation
        WHEN year(depart) <> annee OR month(depart) <> 3 THEN 'Départ hors de mars'
    END AS motif_exclusion
```

**Zones du péage, déduites des données** (`dim_zone.sql`)

```sql
-- Une zone est dans le périmètre du péage si plus de la moitié
-- des courses faites entièrement à l'intérieur l'ont payé en 2025
WITH peage AS (
    SELECT PULocationID AS id_zone
    FROM {{ source('tlc', 'hvfhv_2025') }}
    WHERE PULocationID = DOLocationID
    GROUP BY PULocationID
    HAVING avg(CAST(cbd_congestion_fee > 0 AS INTEGER)) > 0.5
)
SELECT
    z.*,
    p.id_zone IS NOT NULL AS zone_peage
FROM {{ ref('stg_zones') }} z
LEFT JOIN peage p USING (id_zone)
```

**Règle du choix mutuel** (`ia/aligner.py`)

```python
def choix_mutuel(scores):
    """Vaut 1 si les deux colonnes se choisissent l'une l'autre, sinon 0."""
    meilleur_appli = scores.argmax(axis=1)
    meilleur_taxi = scores.argmax(axis=0)
    resultat = np.zeros(scores.shape, dtype=int)
    for i, j in enumerate(meilleur_appli):
        if meilleur_taxi[j] == i:
            resultat[i, j] = 1
    return resultat
```

# Annexe 3. Requêtes et résultats des six questions

Les requêtes sont lancées dans `notebooks/03_reponses.ipynb`, sur les tables nettoyées.

**Q1. Effet du péage de Manhattan**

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

Résultat :

| Service | Zone, 2024 | Zone, 2025 | Évolution zone (%) | Évolution ailleurs (%) | Différence (points) |
|---|---:|---:|---:|---:|---:|
| Lyft | 1 880 815 | 1 976 186 | 5,1 | 6,9 | −1,8 |
| Taxi Flex Fare | 332 265 | 605 597 | 82,3 | 234,1 | −151,9 |
| Taxi hors Flex Fare | 2 273 179 | 2 321 498 | 2,1 | 0,8 | 1,3 |
| Uber | 5 155 630 | 4 444 600 | −13,8 | −4,5 | −9,2 |
| Total | 9 641 889 | 9 347 881 | −3,0 | 0,1 | −3,2 |


**Q2. Part des taxis selon le secteur et le moment**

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

Résultat :

| Secteur | Courses | Part taxi (%) | Nuit | Pointe matin | Journée | Pointe soir | Soirée |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zone du péage | 7 490 887 | 31,6 | 27,1 | 25,4 | 32,1 | 34,9 | 33,1 |
| Reste de Manhattan | 3 663 656 | 31,6 | 13,5 | 27,9 | 36,3 | 36,1 | 29,6 |
| JFK et LaGuardia | 1 027 659 | 25,1 | 20,5 | 24,4 | 26,0 | 27,5 | 23,6 |
| Queens | 3 699 185 | 2,9 | 3,6 | 2,5 | 2,4 | 3,0 | 3,6 |
| Brooklyn | 5 645 431 | 2,5 | 3,4 | 2,7 | 1,9 | 2,4 | 2,7 |
| Bronx | 2 755 957 | 1,2 | 1,4 | 1,6 | 1,0 | 1,0 | 1,2 |
| Staten Island | 320 452 | 0,1 | 0,2 | 0,2 | 0,1 | 0,1 | 0,1 |


**Q3. Part du prix de base non versée au chauffeur**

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

Résultat :

| Opérateur | Année | Courses | Prix de base ($) | Paie ($) | Part non versée (%) |
|---|---|---:|---:|---:|---:|
| Lyft | 2024 | 5 658 673 | 24,86 | 19,50 | 21,6 |
| Lyft | 2025 | 5 926 944 | 25,16 | 19,70 | 21,7 |
| Uber | 2024 | 15 616 336 | 25,80 | 19,58 | 24,1 |
| Uber | 2025 | 14 541 366 | 28,74 | 20,66 | 28,1 |


**Q4. Temps d'attente selon le véhicule demandé**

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

Résultat :

| Opérateur | Demande | Courses | Attente médiane (min) | 9 sur 10 attendent moins de (min) |
|---|---|---:|---:|---:|
| Lyft | Véhicule ordinaire | 5 882 702 | 4,30 | 8,42 |
| Lyft | Véhicule accessible | 10 720 | 5,80 | 11,38 |
| Uber | Véhicule ordinaire | 14 383 045 | 3,95 | 8,55 |
| Uber | Véhicule accessible | 39 125 | 7,80 | 14,17 |


**Q4. Temps d'attente par quartier**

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

Résultat, 10 premières lignes sur 241 :

| Arrondissement | Quartier | Courses | Attente médiane (min) |
|---|---|---:|---:|
| Manhattan | Randalls Island | 5 646 | 7,57 |
| Queens | Hammels/Arverne | 35 130 | 6,55 |
| Queens | Far Rockaway | 49 556 | 6,30 |
| Queens | Rockaway Park | 12 443 | 6,22 |
| Staten Island | Charleston/Tottenville | 8 766 | 6,17 |
| Queens | JFK Airport | 366 532 | 6,07 |
| Staten Island | Eltingville/Annadale/Prince's Bay | 9 741 | 5,67 |
| Staten Island | Great Kills | 13 951 | 5,62 |
| Staten Island | Arden Heights | 5 674 | 5,60 |
| Staten Island | Oakwood | 7 122 | 5,48 |


**Q4. Temps d'attente par arrondissement**

```sql
SELECT z.arrondissement, count(f.attente_min) AS courses, round(median(f.attente_min), 2) AS attente_mediane
FROM fct_courses f
JOIN dim_service s USING (id_service)
JOIN dim_zone z ON z.id_zone = f.zone_dep
WHERE s.service = 'Appli' AND year(f.depart) = 2025 AND f.zone_dep NOT IN (1, 264, 265)
GROUP BY ALL
ORDER BY attente_mediane
```

Résultat :

| Arrondissement | Courses | Attente médiane (min) |
|---|---:|---:|
| Manhattan | 7 536 789 | 3,77 |
| Brooklyn | 5 446 579 | 4,15 |
| Queens | 4 322 562 | 4,20 |
| Bronx | 2 694 369 | 4,33 |
| Staten Island | 314 510 | 5,08 |


**Q5. Écart de prix à trajet comparable**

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

Résultat :

| Année | Groupes | Prix taxi ($) | Prix application ($) | Écart ($) | Application plus chère (%) |
|---|---:|---:|---:|---:|---:|
| 2024 | 19 555 | 22,16 | 28,63 | 6,46 | 99,2 |
| 2025 | 18 941 | 22,43 | 32,58 | 10,15 | 99,8 |


**Q6. Distance moyenne par arrondissement et par service**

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

Résultat :

| Arrondissement | Taxi (km) | Application (km) |
|---|---:|---:|
| Queens | 18,13 | 10,29 |
| Staten Island | 14,97 | 8,32 |
| Manhattan | 3,90 | 8,31 |
| Bronx | 10,21 | 6,91 |
| Brooklyn | 8,11 | 6,62 |

