# Intégration des courses Yellow Taxi et HVFHV de New York

## Partie F. Intelligence artificielle appliquée à l'intégration

### F1. Où l'IA peut aider

| Étape | Usage possible | Notre décision |
|---|---|---|
| **Alignement des schémas** | Trouver les colonnes qui ont le même sens | **Réalisé** |
| Détection d'anomalies | Repérer des courses inhabituelles | Non retenu : nos règles SQL trouvent directement les valeurs impossibles, et une course rare n'est pas forcément fausse |
| Imputation | Deviner les valeurs manquantes | Non retenu : nous préférons une valeur absente à une valeur inventée |
| Documentation | Proposer des descriptions de colonnes | Utilisé avec relecture (F7) |

### F2. Fiche technique

**Tâche.** Trouver quelle colonne Yellow correspond à quelle colonne HVFHV. Avec les schémas de 2025, il y a 20 × 25 = **500 paires** à juger.

| Élément | Valeur |
|---|---|
| Modèle | `sentence-transformers/all-MiniLM-L6-v2`, déjà entraîné |
| Version | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` |
| Bibliothèque | sentence-transformers 6.3.0 |
| Entrée | Une phrase en anglais par colonne : `ia/descriptions.csv` |
| Sortie | 384 nombres par phrase, qui représentent son sens |
| Score | Similarité cosinus entre deux phrases |
| Règle de décision | Choix mutuel : le lien est proposé si chaque colonne est la préférée de l'autre |
| Entraînement et prompt | Aucun |
| Graine | Sans objet : aucun tirage au hasard, et deux exécutions donnent le même fichier |

**Pourquoi le choix mutuel ?** Il ne demande aucun seuil. Nous ne pouvons donc pas régler un paramètre pour améliorer la note.

**Base de référence.** La même règle est appliquée à la ressemblance des **noms** de colonnes, lettre par lettre (rapidfuzz 3.14.7).

**Exécution**, depuis la racine du projet :

```
uv run python ia/aligner.py
uv run python ia/evaluer.py
```

### F3. Vérité terrain

| Élément | Valeur |
|---|---|
| Cas annotés | Les 500 paires possibles, donc sans tirage |
| Annotateurs | Mohamed Bouazza et une seconde personne, qui a participé seulement à l'annotation. Chacun de son côté, avant de voir les réponses de l'IA |
| Paires annotées en double | 500 sur 500 |
| Paires en accord | 498 |
| **Kappa de Cohen** | **0,898** |

**Protocole.** Pour chaque colonne Yellow, l'annotateur écrit la colonne HVFHV de même sens, ou « aucune ». Chaque ligne donne 25 réponses.

**Désaccords.** Il y en a deux : `tip_amount` avec `tips`, et `Airport_fee` avec `airport_fee`.

**Règle finale, dite stricte.** Deux colonnes sont reliées seulement si leur définition est la même. Nous répondons donc « non » aux deux désaccords :

| Paire | Différence | Vérification sur mars 2025 |
|---|---|---|
| Pourboires | Yellow n'enregistre pas les espèces | Pourboire présent dans 93,7 % des courses payées par carte et 0,05 % en espèces |
| Frais d'aéroport | Yellow les facture au départ seulement | Course qui arrive à JFK ou LaGuardia : frais dans 0,8 % des cas en taxi et 97,6 % en application |

Cette règle nous a aussi fait changer `fare_amount` avec `base_passenger_fare`, que nous avions d'abord reliés tous les deux. L'un est calculé par le compteur, l'autre est fixé par la plateforme (C3).

Le corrigé strict contient **8 liens**. Le corrigé large, qui accepte le même type d'information, en contient **11**.

**Limite.** Nous connaissions déjà la table de mapping C2 avant d'annoter. Nos réponses ne sont donc pas totalement indépendantes du projet.

### F4. Performances

**Règle stricte, 8 vrais liens (résultat principal)**

| Méthode | Proposés | Corrects | Précision | Rappel | F1 | Exactitude |
|---|---:|---:|---:|---:|---:|---:|
| Toujours « non » | 0 | 0 | 0 % | 0 % | 0 % | 98,4 % |
| Noms | 12 | 7 | 58,3 % | 87,5 % | 70,0 % | 98,8 % |
| **IA** | **13** | **8** | **61,5 %** | **100 %** | **76,2 %** | **99,0 %** |

**Règle large, 11 vrais liens**

| Méthode | Proposés | Corrects | Précision | Rappel | F1 | Exactitude |
|---|---:|---:|---:|---:|---:|---:|
| Toujours « non » | 0 | 0 | 0 % | 0 % | 0 % | 97,8 % |
| Noms | 12 | 8 | 66,7 % | 72,7 % | 69,6 % | 98,6 % |
| **IA** | **13** | **9** | **69,2 %** | **81,8 %** | **75,0 %** | **98,8 %** |

**Lecture**

- L'exactitude est trompeuse : répondre toujours « non » donne 98,4 % sans trouver un seul lien. Nous utilisons donc le F1.
- L'IA est devant dans les deux cas, mais de **un seul lien** : `trip_distance` avec `trip_miles`. La méthode des noms choisit `trip_time`, qui partage plus de lettres.
- Avec 8 liens, un seul lien change le rappel de 12,5 points. Nous ne pouvons pas conclure que l'IA est meilleure en général.
- Le rappel de 100 % dépend de la règle stricte. Avec la règle large, l'IA rate `tip_amount` et `fare_amount`.

### F5. Cas d'échec

L'IA propose cinq faux liens avec la règle stricte.

| Lien proposé | Score | Explication probable |
|---|---:|---|
| `Airport_fee` et `airport_fee` | 0,91 | Phrases presque identiques. L'IA ne distingue pas « départs » de « départs et arrivées » |
| `payment_type` et `shared_request_flag` | 0,63 | Les deux phrases parlent du passager et de son trajet |
| `passenger_count` et `shared_match_flag` | 0,53 | Les mots « passenger » et « vehicle » sont dans les deux phrases |
| `VendorID` et `dispatching_base_num` | 0,48 | Les deux phrases parlent d'un acteur lié à la course |
| `store_and_fwd_flag` et `on_scene_datetime` | 0,44 | Aucun sens commun : c'est le choix le moins mauvais |

**Cause principale.** Les quatre dernières colonnes Yellow n'ont pas d'équivalent dans HVFHV. Le choix mutuel cherche toujours une préférée et reconnaît mal les colonnes sans partenaire.

**Pourquoi ne pas ajouter un seuil ?** Des faux liens (0,63) ont un score plus haut que de vrais liens (0,58 pour les horaires). Aucun seuil ne sépare les deux groupes.

### F6. Risques et validation humaine

| Risque | Observation | Contrôle |
|---|---|---|
| **Faux positifs** | 5 propositions sur 13 | Un humain valide chaque lien avant usage |
| **Faux négatifs** | 0 avec la règle stricte, 2 avec la règle large | Relire aussi les colonnes sans lien proposé |
| **Différence de règle invisible** | `Airport_fee`, score de 0,91 | Lire les dictionnaires et vérifier dans les données |
| **Liens par calcul** | L'IA compare une colonne à une colonne. Elle ne trouve ni la durée (arrivée moins départ) ni le prix hors pourboire | Définis à la main en C2 |
| **Biais des descriptions** | Trois liens sur huit ont une phrase identique des deux côtés, donc trop facile | Signalé ici, descriptions non modifiées après l'évaluation |
| **Opacité** | Le modèle n'explique pas ses choix | Nos explications de F5 sont des interprétations |
| **Hallucination** | Le modèle ne produit pas de texte. Il choisit dans une liste fermée | Sans objet |
| **Coût** | Modèle gratuit de 91 Mo, exécuté sur l'ordinateur | Faible |
| **Reproductibilité** | Version du modèle fixée | Résultat identique à chaque exécution |

**Validation humaine obligatoire :** avant d'ajouter un lien au pipeline, et à chaque nouvelle colonne publiée par la TLC. L'IA ne modifie jamais les données.

### F7. Déclaration d'usage de l'IA générative

| Outil | Tâche | Vérification |
|---|---|---|
| Claude (Anthropic, Claude Opus 5.6) | Code proposé : SQL du pipeline, 5 tests dbt, scripts `aligner.py` et `evaluer.py` | Intégré, exécuté et contrôlé par Mohamed Bouazza : tests dbt, comparaison de deux exécutions |
| Claude | Descriptions courtes des 45 colonnes, écrites à partir des dictionnaires de la TLC | Relues par Mohamed Bouazza |
| Claude | Mesures de G1, G2 et G3 | Requêtes fournies en annexe de G, à relancer avant le rendu |
| Claude | Rédaction des rapports A à G et du README | A, B, C et E relus par Mohamed Bouazza. D, F et G : relecture à faire avant le rendu |

**Ce qui vient de l'étudiant.** Mohamed Bouazza a dirigé le projet, pris les décisions, créé et lancé le pipeline sur son ordinateur, et contrôlé les résultats. Les annotations des deux grilles et la règle finale ne viennent pas de l'IA.

**Transparence sur le corrigé.** Claude nous a signalé que `fare_amount` ne respectait pas notre règle stricte. Il avait déjà testé le modèle et savait que l'IA ratait ce lien. Nous avons pris la décision sans connaître ce résultat. Comme elle avantage l'IA, nous donnons aussi la note large.
