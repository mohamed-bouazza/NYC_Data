# Intégration des taxis jaunes et des VTC de New York

Ce projet réunit les courses Yellow Taxi et HVFHV (Uber, Lyft) de mars 2024
et mars 2025 dans un modèle en étoile : 49,5 millions de courses.

## Prérequis

- [uv](https://docs.astral.sh/uv/) installé
- 12 Go d'espace disque libre, 8 Go de mémoire conseillés

## Exécution

Depuis la racine du projet :

```
uv sync
uv run python scripts/extraire.py
cd pipeline
uv run dbt build
```

- `extraire.py` télécharge les données de la TLC (1,14 Go) et vérifie leur empreinte.
- `dbt build` nettoie les données, construit les tables et lance les tests.

Ouvrir ensuite `notebooks/03_reponses.ipynb` et lancer toutes les cellules : il répond aux
six questions et enregistre les résultats dans `outputs/`.

Pour la partie IA, depuis la racine :

```
uv run python ia/aligner.py
uv run python ia/evaluer.py
```

Fermer les notebooks avant de lancer `dbt build` : DuckDB n'accepte qu'un seul
programme en écriture.

## Résultat attendu

- `PASS=32 ERROR=0`
- `fct_courses` : 49 446 642 courses
- `quarantaine` : 98 910 lignes

## Vérifier que deux exécutions sont identiques

Après chaque `dbt build`, depuis `pipeline` :

```
uv run dbt show --inline "select count(*) as lignes, bit_xor(hash(f)) as signature from {{ ref('fct_courses') }} f"
```

La signature est calculée sur toutes les valeurs de la table. Elle doit être la
même après chaque exécution.

## Organisation

| Dossier | Contenu |
|---|---|
| `scripts/` | Téléchargement des données |
| `pipeline/models/` | Transformations SQL : staging, intermediate, marts |
| `pipeline/tests/` | Tests des règles métier |
| `notebooks/` | Exploration et réponses aux questions |
| `outputs/` | Résultats et manifeste des sources |
| `ia/` | Alignement des colonnes par IA et évaluation |
| `docs/` | Rapport |

## Source

Données : NYC Taxi and Limousine Commission (TLC).
Les fichiers bruts ne sont pas republiés dans ce dépôt.
