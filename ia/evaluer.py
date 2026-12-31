"""Mesure l'accord entre les deux annotateurs, puis note chaque méthode."""

import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, cohen_kappa_score, precision_recall_fscore_support

IA = Path(__file__).resolve().parent
paires = pd.read_csv(IA / "propositions.csv", sep=";", encoding="utf-8-sig")


def lire_grille(nom):
    """Transforme une grille de 20 lignes en 500 réponses 0 ou 1."""
    grille = pd.read_csv(IA / nom, sep=None, engine="python", encoding="utf-8-sig", dtype=str)
    vides = grille.loc[grille["colonnes_appli"].isna(), "colonne_taxi"].tolist()
    if vides:
        sys.exit(f"{nom} : écris une colonne ou « aucune » pour {vides}")
    connues = set(paires["colonne_appli"])
    liens = set()
    for _, ligne in grille.iterrows():
        for b in ligne["colonnes_appli"].split(","):
            b = b.strip()
            if b.lower() == "aucune":
                continue
            if b not in connues:
                sys.exit(f"{nom} : « {b} » n'est pas une colonne appli")
            liens.add((ligne["colonne_taxi"].strip(), b))
    return [int((a, b) in liens) for a, b in zip(paires["colonne_taxi"], paires["colonne_appli"])]


paires["humain_1"] = lire_grille("grille_1.csv")
paires["humain_2"] = lire_grille("grille_2.csv")
print("Kappa de Cohen :", round(cohen_kappa_score(paires["humain_1"], paires["humain_2"]), 3))

desaccords = paires[paires["humain_1"] != paires["humain_2"]]
if (IA / "grille_finale.csv").exists():
    paires["verite"] = lire_grille("grille_finale.csv")
elif desaccords.empty:
    paires["verite"] = paires["humain_1"]
else:
    print(desaccords[["colonne_taxi", "colonne_appli", "humain_1", "humain_2"]].to_string(index=False))
    sys.exit("Discutez ces désaccords, puis écrivez la version commune dans grille_finale.csv")

paires["toujours_non"] = 0


def noter(verite, fichier):
    """Compare chaque méthode à un corrigé et enregistre les notes."""
    bilan = []
    for nom, colonne in (("Toujours non", "toujours_non"), ("Noms", "choix_noms"), ("IA (embeddings)", "choix_ia")):
        p, r, f, _ = precision_recall_fscore_support(
            verite, paires[colonne], average="binary", zero_division=0)
        bilan.append([nom, int(paires[colonne].sum()), int((paires[colonne] & verite).sum()),
                      round(p, 3), round(r, 3), round(f, 3), round(accuracy_score(verite, paires[colonne]), 3)])
    bilan = pd.DataFrame(bilan, columns=["methode", "proposes", "corrects", "precision", "rappel", "f1", "exactitude"])
    print(f"Vrais liens : {verite.sum()} sur {len(paires)}")
    print(bilan.to_string(index=False))
    bilan.to_csv(IA / fichier, sep=";", index=False, encoding="utf-8-sig")


print("\nRègle stricte : même définition")
noter(paires["verite"], "resultats.csv")

# Règle large : même type d'information, un lien suffit s'il est vu par un des deux annotateurs
print("\nRègle large : même type d'information")
noter(paires[["humain_1", "humain_2"]].max(axis=1), "resultats_large.csv")

erreurs = paires[paires["choix_ia"] != paires["verite"]].sort_values("score_ia", ascending=False)
erreurs.to_csv(IA / "erreurs_ia.csv", sep=";", index=False, encoding="utf-8-sig")
print(f"\nErreurs de l'IA : {len(erreurs)}, détail dans erreurs_ia.csv")
