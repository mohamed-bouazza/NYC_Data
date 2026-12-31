# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie D. Choisir l'architecture

### D1. Approche retenue

Nous retenons une approche **ELT matérialisée** : les fichiers bruts sont gardés tels quels, transformés en SQL dans DuckDB avec dbt, puis enregistrés dans une table finale.

| Approche | Avantage | Limite dans notre cas | Décision |
|---|---|---|---|
| **ELT dans DuckDB avec dbt** | Le brut est conservé. Une règle se corrige sans tout télécharger à nouveau | Prend de l'espace disque : 6,7 Go | **Retenue** |
| ETL | Charge seulement des données propres | Une erreur de règle oblige à reprendre depuis l'extraction | Écartée |
| Entrepôt cloud | Supporte de très gros volumes | Coût et compte à gérer, pour 1,1 Go de fichiers | Écartée |
| Lakehouse | Gère de nombreux fichiers et utilisateurs | Trop complexe pour deux mois et un seul poste | Écartée, à revoir en G4 |
| **Virtualisation** | Aucune copie des données | Tout le nettoyage est recalculé à chaque requête | **Écartée, comparée par la mesure en G1** |

**Exemple de l'intérêt de l'ELT.** Un test a montré que 104 prix à 0 $ étaient marqués valides (E4). Nous avons corrigé une ligne de SQL et relancé `dbt build`, sans nouvelle extraction.

### D2. Batch ou streaming

Nous choisissons le **batch mensuel**.

| Élément | Valeur | Conséquence |
|---|---|---|
| Publication de la TLC | Un fichier par mois, environ deux mois de retard | Le temps réel est impossible avec cette source |
| Besoin des utilisateurs | Décisions sur le péage, les tarifs et les règles | Une mise à jour par mois suffit |
| Durée de traitement | 50 à 79 secondes pour 49,5 millions de lignes | Relancer chaque mois ne coûte presque rien |
| Latence acceptable | Quelques jours après la publication | Pas besoin d'un traitement continu |

Le streaming ajouterait des outils à maintenir sans donner une information plus récente.

### D3. Flux complet

```mermaid
flowchart LR
    A[Fichiers TLC<br/>4 Parquet + 1 CSV] --> B[extraire.py<br/>empreinte SHA-256]
    B --> C[(Brut<br/>data/raw)]
    C --> D[Staging<br/>noms et types communs]
    D --> E[Intermediate<br/>fusion et règles C4]
    E --> F[(Quarantaine<br/>113 053 lignes)]
    E --> G[(Étoile<br/>1 table de faits, 3 dimensions)]
    G --> H[Contrôle qualité<br/>25 tests dbt]
    H --> I[Notebooks et CSV]
```

| Étape | Rôle |
|---|---|
| **Ingestion** | Télécharge les 5 fichiers et s'arrête si leur empreinte a changé |
| **Stockage brut** | Garde les fichiers d'origine, jamais modifiés |
| **Staging** | Donne les mêmes noms de colonnes aux deux sources, sans copie |
| **Intermediate** | Réunit les courses et applique les règles de C4 |
| **Quarantaine** | Garde les lignes écartées avec leur motif, pour pouvoir les vérifier |
| **Étoile** | Fournit les tables utilisées pour les réponses |
| **Contrôle qualité** | Vérifie les clés, les relations et les règles métier |
| **Mise à disposition** | Notebooks et fichiers de résultats agrégés |

L'IA n'est pas dans ce flux automatique. Elle propose des correspondances entre colonnes, qu'un humain valide (partie F).

### D4. Grille de compromis

| Critère | Notre solution | Point fort ou limite |
|---|---|---|
| **Coût** | Outils gratuits, un seul ordinateur | Fort |
| **Complexité** | SQL et une commande principale, `dbt build` | Fort |
| **Performance** | 0,15 à 1,31 s par requête testée (G1) | Fort |
| **Évolutivité** | Limitée à la mémoire et au disque d'un poste | Limite |
| **Fraîcheur** | Mensuelle, comme la source | Suffisante |
| **Maintenabilité** | Règles séparées par étape, 25 tests, code dans Git | Fort |

Nous acceptons une évolutivité limitée pour gagner en simplicité.

### D5. Gouvernance et lignage

**Documentation**

| Élément | Où il se trouve |
|---|---|
| Métadonnées techniques | `outputs/manifeste_sources.csv` : fichier, date, empreinte |
| Catalogue | Descriptions des tables et colonnes dans les fichiers `.yml` de dbt |
| Vocabulaire commun | Glossaire et table d'équivalence en C3 |
| Lignage des tables | Graphe produit par `dbt docs generate` |

**Responsabilités**

| Rôle | Responsabilité | Personne |
|---|---|---|
| Producteur | Publie les données d'origine | TLC |
| Responsable de la donnée | Valide les définitions et les règles | Mohamed Bouazza |
| Responsable technique | Maintient le pipeline et les tests | Mohamed Bouazza |

**Exemple de lignage : le prix de la course `yellow_2025-1204`**

L'identifiant donne le fichier et le numéro de ligne d'origine.

| Étape | Valeur |
|---|---|
| Fichier brut | `yellow_tripdata_2025-03.parquet`, ligne 1204 |
| Valeurs brutes | `total_amount` = 20,41 $, `tip_amount` = 1,86 $ |
| `stg_yellow` | 20,41 − 1,86 = 18,55 $ |
| `int_courses` | Prix arrondi au centime, marqué valide, car il est compris entre 0 et 1 000 $ |
| `fct_courses` | `prix_hors_pourboire` = **18,55 $** |

La même course permet de vérifier la distance : 1,64 mile × 1,609 = 2,6388 km.
