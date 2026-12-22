import sqlite3
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config as C
import construire_base
from modelisation import charger, deviance_poisson, gini, glm_frequence, matrice


@pytest.fixture(scope="module")
def d():
    if not C.BASE.exists():
        construire_base.main()
    return charger()


def test_charge_totale(d):
    assert len(d) == 677_991
    assert d["charge"].sum() == pytest.approx(pd.read_csv(C.RAW / "freMTPL2sev.csv.gz")["ClaimAmount"].sum())
    assert (d["charge_ecretee"] <= d["charge"] + 1e-6).all()


def test_glm_equilibre_par_modalite(d):
    """Propriété du GLM Poisson à lien log : dans chaque classe, sinistres prévus = sinistres observés."""
    m = glm_frequence(d)
    prevu = np.asarray(m.predict(matrice(d, C.VARIABLES), offset=np.zeros(len(d)))) * d["exposition"]
    for v in C.VARIABLES:
        t = pd.DataFrame({"v": d[v], "p": prevu, "n": d["n"]}).groupby("v", observed=True).sum()
        assert np.allclose(t["p"], t["n"], rtol=1e-4)


def test_profils_identiques_dans_le_meme_bloc(d):
    from sklearn.model_selection import GroupKFold
    a, t = next(GroupKFold(C.N_BLOCS).split(d, groups=d["groupe"]))
    assert not set(d["groupe"].iloc[a]) & set(d["groupe"].iloc[t])


def test_mesures():
    e = np.ones(4)
    assert deviance_poisson(np.array([1, 2]), np.array([1.0, 2.0]), np.ones(2)) == pytest.approx(0)
    assert gini([0, 0, 0, 1], [1, 1, 1, 1], e) == pytest.approx(0)      # tarif unique
    assert gini([0, 0, 0, 1], [1, 2, 3, 4], e) == pytest.approx(0.75)   # tri parfait
    assert gini([0, 0, 0, 1], [4, 3, 2, 1], e) == pytest.approx(-0.75)  # tri inversé


def test_controles_sql():
    with sqlite3.connect(C.BASE) as con:
        t = pd.read_sql((C.SQL / "03_controles.sql").read_text(encoding="utf-8"), con)
    assert (t["valeur"] == t["attendu"]).all()
