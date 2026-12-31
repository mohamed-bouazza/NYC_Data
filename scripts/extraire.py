"""Télécharge les fichiers de la TLC et vérifie qu'ils sont identiques à la première extraction."""

import csv
import hashlib
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import duckdb

BASE = "https://d37ci6vzurychx.cloudfront.net"
FICHIERS = [
    "trip-data/yellow_tripdata_2024-03.parquet",
    "trip-data/yellow_tripdata_2025-03.parquet",
    "trip-data/fhvhv_tripdata_2024-03.parquet",
    "trip-data/fhvhv_tripdata_2025-03.parquet",
    "misc/taxi_zone_lookup.csv",
]
# Colonnes indispensables au pipeline : leur absence signale un changement de format
COLONNES = {
    "yellow": {"VendorID", "tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID", "DOLocationID",
               "trip_distance", "total_amount", "tip_amount", "payment_type"},
    "fhvhv": {"hvfhs_license_num", "request_datetime", "pickup_datetime", "dropoff_datetime", "PULocationID",
              "DOLocationID", "trip_miles", "trip_time", "base_passenger_fare", "driver_pay", "wav_request_flag"},
    "taxi": {"LocationID", "Borough", "Zone", "service_zone"},
}
RACINE = Path(__file__).resolve().parent.parent
BRUT = RACINE / "data" / "raw"
MANIFESTE = RACINE / "outputs" / "manifeste_sources.csv"


def telecharger(url, chemin):
    """Télécharge dans un fichier temporaire, puis le renomme : jamais de fichier incomplet.

    Renvoie la date de mise en ligne annoncée par le serveur."""
    temporaire = chemin.with_suffix(".part")
    try:
        _, entetes = urllib.request.urlretrieve(url, temporaire)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"STOP : {url} répond {e.code}. L'adresse a peut-être changé, voir la page de la TLC.")
    except (urllib.error.URLError, urllib.error.ContentTooShortError) as e:
        temporaire.unlink(missing_ok=True)
        raise SystemExit(f"STOP : téléchargement impossible ou interrompu pour {url} ({e.reason})")
    temporaire.replace(chemin)
    return entetes.get("Last-Modified", "")


def verifier_format(chemin):
    """Vérifie que le fichier est lisible et contient les colonnes attendues."""
    try:
        trouvees = {ligne[0] for ligne in duckdb.sql(f"DESCRIBE SELECT * FROM '{chemin.as_posix()}'").fetchall()}
    except duckdb.Error as e:
        raise SystemExit(f"STOP : {chemin.name} est illisible, le format a peut-être changé ({e})")
    absentes = COLONNES[chemin.name.split("_")[0]] - trouvees
    if absentes:
        raise SystemExit(f"STOP : colonnes absentes de {chemin.name} : {sorted(absentes)}")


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
    (RACINE / "data" / "processed").mkdir(exist_ok=True)  # dossier de la base créée par dbt
    reference = lire_reference()
    lignes = []

    for fichier in FICHIERS:
        url = f"{BASE}/{fichier}"
        chemin = BRUT / Path(fichier).name
        version = ""

        # 1. Télécharger seulement si le fichier est absent
        if not chemin.exists():
            print(f"Téléchargement : {chemin.name}")
            version = telecharger(url, chemin)

        # 2. Vérifier le format, puis comparer avec la première extraction
        verifier_format(chemin)
        sha = empreinte(chemin)
        attendu = reference.get(chemin.name)
        if attendu and sha != attendu:
            raise SystemExit(f"STOP : {chemin.name} a changé depuis la première extraction")
        print(f"{'Identique' if attendu else 'Nouveau'} : {chemin.name}")
        lignes.append([chemin.name, chemin.stat().st_size, sha, version, date.today().isoformat(), url])

    # 3. La première fois seulement, enregistrer la référence
    if not reference:
        MANIFESTE.parent.mkdir(exist_ok=True)
        with open(MANIFESTE, "w", newline="", encoding="utf-8") as f:
            ecrire = csv.writer(f)
            ecrire.writerow(["fichier", "octets", "sha256", "version_en_ligne", "date_telechargement", "url"])
            ecrire.writerows(lignes)
        print("Manifeste de référence créé")


if __name__ == "__main__":
    main()
