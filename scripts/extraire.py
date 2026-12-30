import csv
import hashlib
import urllib.request
from pathlib import Path

BASE = "https://d37ci6vzurychx.cloudfront.net"
FICHIERS = [
    "trip-data/yellow_tripdata_2024-03.parquet",
    "trip-data/yellow_tripdata_2025-03.parquet",
    "trip-data/fhvhv_tripdata_2024-03.parquet",
    "trip-data/fhvhv_tripdata_2025-03.parquet",
    "misc/taxi_zone_lookup.csv",
]
RACINE = Path(__file__).resolve().parent.parent
BRUT = RACINE / "data" / "raw"
MANIFESTE = RACINE / "outputs" / "manifeste_sources.csv"


def empreinte(chemin):
    """Calcule la signature du fichier : si un seul octet change, elle change."""
    with open(chemin, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def lire_reference():
    """Lit les empreintes de la première extraction, si elles existent."""
    if not MANIFESTE.exists():
        return {}
    with open(MANIFESTE, newline="", encoding="utf-8") as f:
        return {ligne["fichier"]: ligne["sha256"] for ligne in csv.DictReader(f)}


def main():
    BRUT.mkdir(parents=True, exist_ok=True)
    reference = lire_reference()
    lignes = []

    for fichier in FICHIERS:
        url = f"{BASE}/{fichier}"
        chemin = BRUT / Path(fichier).name

        # 1. Télécharger seulement si le fichier est absent
        if not chemin.exists():
            print(f"Téléchargement : {chemin.name}")
            temporaire = chemin.with_suffix(".part")
            urllib.request.urlretrieve(url, temporaire)
            temporaire.replace(chemin)

        # 2. Comparer avec la première extraction
        sha = empreinte(chemin)
        attendu = reference.get(chemin.name)
        if attendu and sha != attendu:
            raise SystemExit(f"STOP : {chemin.name} a changé depuis la première extraction")
        print(f"{'Identique' if attendu else 'Nouveau'} : {chemin.name}")
        lignes.append([chemin.name, chemin.stat().st_size, sha, url])

    # 3. La première fois seulement, enregistrer la référence
    if not reference:
        MANIFESTE.parent.mkdir(exist_ok=True)
        with open(MANIFESTE, "w", newline="", encoding="utf-8") as f:
            ecrire = csv.writer(f)
            ecrire.writerow(["fichier", "octets", "sha256", "url"])
            ecrire.writerows(lignes)
        print("Manifeste de référence créé")


if __name__ == "__main__":
    main()