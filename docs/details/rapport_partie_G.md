# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie G. Discussion, éthique et passage à l'échelle

### G1. Bilan du choix d'architecture

Nous comparons notre table matérialisée à l'alternative écartée en D1, la virtualisation. Dans la version virtuelle, les mêmes modèles dbt sont créés comme des vues : le nettoyage est recalculé à chaque requête.

| Requête | Matérialisée | Virtuelle | Rapport |
|---|---:|---:|---:|
| Volume par service et par année | 0,15 s | 5,68 s | 39 fois |
| Part des taxis par heure | 0,15 s | 10,80 s | 72 fois |
| Prix médian par service | 1,31 s | 19,58 s | 15 fois |
| Dix liaisons les plus fréquentes | 0,33 s | 6,60 s | 20 fois |

Durées médianes, après une première lecture, sur une machine Linux de 2 cœurs et 7 Go de mémoire. Script : `scripts/comparer_virtuel.py`.

| Critère | Matérialisée | Virtuelle |
|---|---|---|
| **Qualité** | Résultats de référence | Identiques sur les quatre requêtes |
| **Construction** | 50 à 79 s avec les tests (E1) | Moins d'une seconde |
| **Espace disque** | 6,7 Go, en plus de 1,1 Go de fichiers bruts | Presque rien |
| **Complexité** | Relancer `dbt build` après un changement | Toujours à jour |

**Conclusion.** La qualité est la même. Nous échangeons de l'espace disque contre des réponses 15 à 72 fois plus rapides. La virtualisation resterait intéressante pour quelques requêtes isolées.

**Limite.** La toute première lecture après l'ouverture de la base est plus lente dans les deux cas, jusqu'à 18 s pour la version matérialisée.

### G2. Risque de ré-identification

Les fichiers ne contiennent aucun nom. Mais une personne qui connaît le quartier et l'heure de départ d'un voisin peut retrouver sa course, si elle est presque seule. Elle apprend alors sa destination et le prix payé.

**Combinaisons zone de départ × zone d'arrivée × heure**

| Mesure | Avec la date | Heure de la journée seulement |
|---|---:|---:|
| Combinaisons observées | 15 040 939 | 1 027 529 |
| **Moins de 5 courses** | **12 294 772 (81,7 %)** | **451 895 (44,0 %)** |
| Courses concernées | 19 928 652 (40,3 %) | 899 266 (1,8 %) |
| Courses seules dans leur groupe | 7 615 597 (15,4 %) | 199 436 (0,4 %) |

La version avec la date mesure le vrai risque, car un proche connaît souvent le jour. **Oui, des trajets peuvent être ré-identifiés avec une information extérieure.**

### G3. Minimisation et licence

**Effet de la précision sur le risque**

| Précision conservée | Courses seules dans leur groupe |
|---|---:|
| Zones + minute exacte | 85,6 % |
| Zones + date et heure | 15,4 % |
| Zones + tranche horaire + année | 0,13 % |
| Zones + année | 0,01 % |

**Règles de diffusion**

| Mesure | Justification |
|---|---|
| **Publier des résultats agrégés**, sauf quelques exemples déjà publics | La table détaillée reste sur notre ordinateur |
| **Remplacer l'heure exacte par une tranche horaire** | Réduit les courses seules de 85,6 % à 0,13 % |
| **Masquer les groupes de moins de 5 courses** | Un petit groupe peut révéler un trajet |
| **Supprimer `id_course`** | Il permet de revenir à la ligne d'origine |

La table `fct_courses` garde l'heure exacte et l'identifiant, car ils servent au calcul et au lignage. Elle n'est pas diffusée.

**Licence.** La page de la TLC ne nomme aucune licence et réserve les droits à la Ville de New York (A2). Nous citons la source, nous restons dans un cadre pédagogique et nous ne republions pas les fichiers bruts. Un usage commercial demanderait une confirmation de la TLC. Ces données sont déjà publiques : nos mesures ne suppriment pas ce risque, elles évitent de l'augmenter.

### G4. Limites et évolutions

**Échantillonnage.** Nous n'en avons pas utilisé. Le pipeline traite les 49 545 552 lignes du périmètre. Il n'y a donc pas d'erreur d'échantillonnage sur ces deux mois.

| Limite | Conséquence |
|---|---|
| Deux mois de mars seulement | Rien sur les autres saisons, ni sur la cause des évolutions |
| Un seul ordinateur | Le volume est limité par le disque et la mémoire |
| Lancement manuel | Aucune mise à jour automatique |
| Un test en échec ne bloque pas la table finale | L'utilisateur doit lire le résultat de `dbt build` |
| Alignement des colonnes évalué sur 8 liens | Résultat difficile à généraliser |

**Trois évolutions pour tout l'historique**

| Évolution | Ce qu'elle change |
|---|---|
| **1. Chargement incrémental par mois** | Ajoute le nouveau mois sans recalculer les anciens. Fichiers rangés par année et par mois |
| **2. Exécution automatique** avec un orchestrateur comme Airflow | Télécharge, teste et signale chaque mois. Une colonne inconnue bloque la suite jusqu'à une validation humaine |
| **3. Calcul distribué** avec Spark ou Databricks | Répartit le calcul sur plusieurs machines |

**Ordre de grandeur.** Notre périmètre contient environ 25 millions de lignes par mois. Sept ans feraient donc environ 2 milliards de lignes. C'est une estimation, car le volume change d'un mois à l'autre.

## Annexe. Requêtes de la partie G

**G2, avec la date.** Pour l'heure de la journée seulement, remplacer `date_trunc('hour', depart)` par `heure`.

```sql
WITH groupes AS (
    SELECT count(*) AS n
    FROM fct_courses
    GROUP BY zone_dep, zone_arr, date_trunc('hour', depart)
)
SELECT
    count(*)                   AS combinaisons,
    count(*) FILTER (n < 5)    AS moins_de_5,
    sum(n) FILTER (n < 5)      AS courses_concernees,
    count(*) FILTER (n = 1)    AS courses_seules
FROM groupes
```

**G3.** Même requête, avec un autre regroupement : `date_trunc('minute', depart)`, puis `tranche_horaire, year(depart)`, puis `year(depart)`.

**G1.** La version virtuelle est une copie du projet où `+materialized: table` devient `+materialized: view` dans `dbt_project.yml`. Chaque requête est lancée quatre fois et nous gardons la médiane des trois derniers lancements. Script : `scripts/comparer_virtuel.py`.
