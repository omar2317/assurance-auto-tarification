"""Charge les données, exécute les scripts SQL, exporte les analyses : python src/construire_base.py"""
import re
import sqlite3
import pandas as pd
from config import BASE, PROCESSED, RAW, SQL


def requetes(texte):
    blocs = re.split(r"^-- @(\w+).*$", texte, flags=re.M)
    return dict(zip(blocs[1::2], blocs[2::2]))


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    BASE.unlink(missing_ok=True)
    con = sqlite3.connect(BASE)
    lire = lambda f: pd.read_csv(RAW / f"{f}.csv.gz")
    lire("freMTPL2freq").to_sql("src_contrats", con, index=False)
    lire("freMTPL2sev").to_sql("src_sinistres", con, index=False)
    for script in ("01_schema.sql", "02_transformation.sql"):
        con.executescript((SQL / script).read_text(encoding="utf-8"))
    controles = pd.read_sql((SQL / "03_controles.sql").read_text(encoding="utf-8"), con)
    print(controles.to_string(index=False))
    if (controles["valeur"] != controles["attendu"]).any():
        raise SystemExit("Un contrôle a échoué.")
    for nom, sql in requetes((SQL / "04_analyses.sql").read_text(encoding="utf-8")).items():
        pd.read_sql(sql, con).to_csv(PROCESSED / f"{nom}.csv", index=False)
    con.commit()
    con.close()


if __name__ == "__main__":
    main()
