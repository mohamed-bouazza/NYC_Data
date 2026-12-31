# Intégration des courses Yellow Taxi et HVFHV de New York

Ce projet réunit les courses des taxis jaunes et celles d'Uber et Lyft (HVFHV), pour mars 2024 et mars 2025, dans un modèle en étoile. Il traite **49 545 552 courses** publiées par la NYC Taxi and Limousine Commission (TLC).

![Architecture du pipeline](docs/schemas/architecture.png)

**Rapport complet :** [docs/rapport.pdf](docs/rapport.pdf), source LaTeX dans [docs/latex](docs/latex)

## Résultats principaux

| Question | Réponse |
|---|---|
| Effet du péage de Manhattan | Uber recule de 13,8 % dans la zone du péage, contre 4,5 % ailleurs |
| Présence des taxis | Environ 32 % des départs à Manhattan, moins de 3 % dans les autres arrondissements, hors aéroports |
| Prix non versé au chauffeur | Uber passe de 24,1 % à 28,1 %. Lyft reste stable |
| Temps d'attente chez Uber | 7,80 min pour un véhicule accessible, contre 3,95 min |
| Écart de prix à trajet comparable | L'application coûte 10,15 $ de plus que le taxi en 2025 |
| Contrôle avec la TLC | Écart de 0,51 % au maximum sur le nombre de courses par jour |

## Prérequis

- [uv](https://docs.astral.sh/uv/) (il installe Python 3.11 et les versions exactes des bibliothèques)
- 15 Go d'espace disque libre et 8 Go de mémoire
- Une connexion Internet pour télécharger les données (1,14 Go) et le modèle d'IA (91 Mo)

## Exécution, étape par étape

Toutes les commandes partent de la racine du projet.

**1. Installer l'environnement**

```
git clone https://github.com/mohamed-bouazza/NYC_Data.git
cd NYC_Data
uv sync
```

**2. Télécharger les données**

```
uv run python scripts/extraire.py
```

Le script vérifie le format et l'empreinte SHA-256 de chaque fichier. Il s'arrête avec un message `STOP` si une adresse, un format ou un contenu a changé.

**3. Construire et tester les tables**

```
cd pipeline
uv run dbt build
cd ..
```

**4. Répondre aux questions**

Ouvrir les notebooks dans l'ordre et lancer toutes les cellules, ou les exécuter en ligne de commande :

```
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/03_reponses.ipynb
```

| Notebook | Contenu |
|---|---|
| `01_exploration.ipynb` | Première lecture des fichiers bruts |
| `02_qualite.ipynb` | Mesures de qualité (partie B) |
| `03_reponses.ipynb` | Réponses aux six questions (partie E) |
| `04_controle_et_vie_privee.ipynb` | Qualité avant et après, comparaison avec la TLC, risque de ré-identification (E4, E6, G2, G3) |

**5. Lancer la partie IA**

```
uv run python ia/aligner.py
uv run python ia/evaluer.py
```

**6. Facultatif : comparer tables et vues (G1)**

```
uv run python scripts/comparer_virtuel.py
```

**7. Facultatif : recompiler le rapport**

```
cd docs/latex
latexmk -xelatex rapport.tex
cd ../..
```

Sur Overleaf : importer le dossier `docs/latex` et choisir le compilateur XeLaTeX.

Fermer les notebooks avant de relancer `dbt build` : DuckDB n'accepte qu'un seul programme en écriture.

## Résultat attendu

| Contrôle | Valeur |
|---|---|
| Fin de `dbt build` | `PASS=34 ERROR=0` |
| Lignes de `fct_courses` | 49 432 499 |
| Lignes de `quarantaine` | 113 053 |
| Signature de `fct_courses` | `14597001106171797340` |

La signature est calculée sur toutes les valeurs de la table. Elle est la même à chaque exécution. Pour la vérifier, depuis `pipeline` :

```
uv run dbt show --inline "select count(*) as lignes, bit_xor(hash(f)) as signature from {{ ref('fct_courses') }} f"
```

## Sources

| Fichier | Version en ligne | Téléchargé le |
|---|---|---|
| `yellow_tripdata_2024-03.parquet` | 22/05/2024 | 28/12/2026 |
| `yellow_tripdata_2025-03.parquet` | 21/05/2025 | 28/12/2026 |
| `fhvhv_tripdata_2024-03.parquet` | 22/05/2024 | 28/12/2026 |
| `fhvhv_tripdata_2025-03.parquet` | 21/05/2025 | 28/12/2026 |
| `taxi_zone_lookup.csv` | 22/02/2024 | 28/12/2026 |

Les adresses, tailles et empreintes sont dans [`outputs/manifeste_sources.csv`](outputs/manifeste_sources.csv). Données : [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Les fichiers bruts ne sont pas republiés ici.

## Reproductibilité

- **Environnement figé :** versions exactes dans `pyproject.toml` et `uv.lock`.
- **Déterminisme :** toutes les courses sont traitées, sans échantillon ni tirage au hasard. Le modèle d'IA est fixé à une version précise et n'est pas entraîné.
- **Contrôles :** 25 tests dbt (23 sur les tables, 2 sur la règle des annulations), empreintes des sources, signature de la table finale.

## Organisation

| Dossier | Contenu |
|---|---|
| `scripts/` | Téléchargement des données, comparaison tables et vues |
| `pipeline/models/` | Transformations SQL : `staging`, `intermediate`, `marts` |
| `pipeline/tests/` | Tests des règles métier |
| `notebooks/` | Exploration, qualité, réponses et contrôles |
| `ia/` | Alignement des colonnes par IA, annotations et évaluation |
| `outputs/` | Résultats et manifeste des sources |
| `docs/` | Rapport (PDF et source LaTeX), schémas et version détaillée de chaque partie |

## Auteur

Mohamed Bouazza, Master Intelligence Artificielle et Sciences des Données, FST Tanger, Université Abdelmalek Essaadi.
