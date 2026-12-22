"""Convertit les fichiers R d'origine en CSV compressés. À lancer une seule fois.

Usage : python src/preparer_donnees.py chemin/vers/CASdatasets/data   (nécessite pyreadr)"""
import sys
from pathlib import Path
import pyreadr
from config import RAW

if __name__ == "__main__":
    for nom in ("freMTPL2freq", "freMTPL2sev"):
        d = next(iter(pyreadr.read_r(Path(sys.argv[1]) / f"{nom}.rda").values()))
        d.to_csv(RAW / f"{nom}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        print(nom, d.shape)
