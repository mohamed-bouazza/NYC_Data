"""Propose des liens entre colonnes taxi et appli : méthode des noms et embeddings."""

from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from sentence_transformers import SentenceTransformer

IA = Path(__file__).resolve().parent
MODELE = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"  # version exacte, pour refaire le même calcul

d = pd.read_csv(IA / "descriptions.csv", sep=";")
taxi = d[d["source"] == "taxi"].reset_index(drop=True)
appli = d[d["source"] == "appli"].reset_index(drop=True)

# Méthode simple : ressemblance des noms, sans les majuscules
scores_noms = np.array([
    [fuzz.ratio(a.lower(), b.lower()) / 100 for b in appli["colonne"]]
    for a in taxi["colonne"]
])

# IA : ressemblance du sens des descriptions
modele = SentenceTransformer(MODELE, revision=REVISION, device="cpu")
v_taxi = modele.encode(taxi["description"].tolist(), normalize_embeddings=True)
v_appli = modele.encode(appli["description"].tolist(), normalize_embeddings=True)
scores_ia = v_taxi @ v_appli.T


def choix_mutuel(scores):
    """Vaut 1 si les deux colonnes se choisissent l'une l'autre, sinon 0."""
    meilleur_appli = scores.argmax(axis=1)
    meilleur_taxi = scores.argmax(axis=0)
    resultat = np.zeros(scores.shape, dtype=int)
    for i, j in enumerate(meilleur_appli):
        if meilleur_taxi[j] == i:
            resultat[i, j] = 1
    return resultat


choix_noms, choix_ia = choix_mutuel(scores_noms), choix_mutuel(scores_ia)

lignes = []
for i, a in enumerate(taxi["colonne"]):
    for j, b in enumerate(appli["colonne"]):
        lignes.append([a, b, round(float(scores_noms[i, j]), 4), choix_noms[i, j],
                       round(float(scores_ia[i, j]), 4), choix_ia[i, j]])

resultat = pd.DataFrame(lignes, columns=[
    "colonne_taxi", "colonne_appli", "score_noms", "choix_noms", "score_ia", "choix_ia"])
resultat.to_csv(IA / "propositions.csv", sep=";", index=False, encoding="utf-8-sig")
print(f"{len(resultat)} paires, {choix_noms.sum()} liens proposés par les noms, {choix_ia.sum()} par l'IA")
