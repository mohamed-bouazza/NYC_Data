"""G1 : compare la durée des requêtes sur les tables enregistrées et sur des vues recalculées à chaque fois."""

import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

import duckdb
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "data" / "processed" / "nyc_mobility.duckdb"
REQUETES = {
    "Volume par service et par année":
        "SELECT year(depart), id_service, count(*) FROM fct_courses GROUP BY ALL ORDER BY ALL",
    "Part des taxis par heure": """
        SELECT heure, round(avg(CAST(s.service = 'Taxi' AS INTEGER)), 6)
        FROM fct_courses JOIN dim_service s USING (id_service) GROUP BY heure ORDER BY heure""",
    "Prix médian par service": """
        SELECT year(depart), s.service, median(prix_hors_pourboire)
        FROM fct_courses JOIN dim_service s USING (id_service)
        WHERE prix_valide AND NOT est_flex_fare GROUP BY ALL ORDER BY ALL""",
    "Dix liaisons les plus fréquentes": """
        SELECT zone_dep, zone_arr, count(*) AS n, round(avg(duree_min), 4)
        FROM fct_courses GROUP BY ALL ORDER BY n DESC, zone_dep, zone_arr LIMIT 10""",
}


def mesurer(con, sql, fois=4):
    """Renvoie le résultat et la durée médiane, sans compter la première lecture."""
    durees = []
    for _ in range(fois):
        debut = time.perf_counter()
        resultat = con.execute(sql).fetchall()
        durees.append(time.perf_counter() - debut)
    return resultat, statistics.median(durees[1:])


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier:
    # Même projet dbt, où chaque table devient une vue
    projet = Path(dossier) / "pipeline"
    shutil.copytree(RACINE / "pipeline", projet, ignore=shutil.ignore_patterns("target", "logs"))
    config = projet / "dbt_project.yml"
    config.write_text(config.read_text(encoding="utf-8").replace("+materialized: table", "+materialized: view"),
                      encoding="utf-8")
    sources = projet / "models" / "staging" / "sources.yml"
    sources.write_text(sources.read_text(encoding="utf-8").replace("../data/raw", (RACINE / "data" / "raw").as_posix()),
                       encoding="utf-8")
    zones = projet / "models" / "staging" / "stg_zones.sql"
    zones.write_text(zones.read_text(encoding="utf-8").replace("../data/raw", (RACINE / "data" / "raw").as_posix()),
                     encoding="utf-8")
    (Path(dossier) / "data" / "processed").mkdir(parents=True)
    subprocess.run(["dbt", "run", "--profiles-dir", "."], cwd=projet, check=True, stdout=subprocess.DEVNULL)

    lignes = []
    with duckdb.connect(BASE, read_only=True) as tables, \
            duckdb.connect(Path(dossier) / "data" / "processed" / BASE.name, read_only=True) as vues:
        for nom, sql in REQUETES.items():
            r1, t1 = mesurer(tables, sql)
            r2, t2 = mesurer(vues, sql)
            lignes.append([nom, round(t1, 2), round(t2, 2), round(t2 / t1), r1 == r2])
            print(f"{nom} : {t1:.2f} s contre {t2:.2f} s")

bilan = pd.DataFrame(lignes, columns=["requete", "tables_s", "vues_s", "rapport", "meme_resultat"])
bilan.to_csv(RACINE / "outputs" / "g1_durees.csv", index=False)
print(bilan.to_string(index=False))
