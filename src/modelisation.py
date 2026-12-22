"""Modèles de fréquence et de coût, évaluation et tarif : python src/modelisation.py"""
import sqlite3
import lightgbm as lgb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.model_selection import GroupKFold
import config as C

X_ML = ["puissance", "age_vehicule", "age_conducteur", "bonus_malus", "densite", "marque", "carburant", "region"]


def charger():
    with sqlite3.connect(C.BASE) as con:
        d = pd.read_sql("SELECT * FROM v_contrats ORDER BY id_contrat", con)
    d["n"] = d["nb_sinistres"].clip(upper=C.MAX_SINISTRES)
    for v in C.VARIABLES:  # la modalité de référence passe en premier
        mods = sorted(d[v].unique())
        d[v] = pd.Categorical(d[v], [C.REFERENCES[v], *[m for m in mods if m != C.REFERENCES[v]]])
    # Contrats au profil strictement identique : ils doivent rester dans le même bloc de validation.
    d["groupe"] = d.groupby(X_ML + ["zone"], observed=True).ngroup()
    return d


def matrice(d, variables):
    """Une colonne 0/1 par modalité, sauf la modalité de référence."""
    X = pd.get_dummies(d[variables], drop_first=True, dtype=float)
    return sm.add_constant(X, has_constant="add")


def glm_frequence(d):
    """Poisson, lien log, exposition en offset. Agréger les profils identiques ne change pas l'estimation.

    scale="X2" (quasi-Poisson) élargit les intervalles, car la variance dépasse la moyenne."""
    a = d.groupby(C.VARIABLES, observed=True)[["n", "exposition"]].sum().reset_index()
    return sm.GLM(a["n"], matrice(a, C.VARIABLES), family=sm.families.Poisson(), offset=np.log(a["exposition"])).fit(scale="X2")


def glm_cout(d):
    """Gamma, lien log, sur le coût moyen écrêté des contrats sinistrés, pondéré par le nombre de sinistres."""
    s = d[d["nb_sinistres"] > 0]
    return sm.GLM(s["charge_ecretee"] / s["nb_sinistres"], matrice(s, C.VARIABLES_COUT),
                  family=sm.families.Gamma(sm.families.links.Log()), var_weights=s["nb_sinistres"]).fit(scale="X2")


def lgbm_frequence(d):
    """Gradient boosting avec perte de Poisson. Le nombre d'arbres est choisi sur 20 % de l'apprentissage."""
    rng = np.random.default_rng(C.GRAINE)
    g = d["groupe"].unique()
    val = d["groupe"].isin(rng.choice(g, len(g) // 5, replace=False))
    X = d[X_ML].copy()
    X[["marque", "carburant", "region"]] = X[["marque", "carburant", "region"]].astype("category")
    p = dict(objective="poisson", learning_rate=0.05, num_leaves=31, min_data_in_leaf=500, feature_fraction=0.8,
             bagging_fraction=0.8, bagging_freq=1, seed=C.GRAINE, deterministic=True, force_row_wise=True,
             num_threads=2, verbose=-1)
    # boost_from_average est ignoré avec init_score : on centre donc l'offset sur la fréquence moyenne.
    base = np.log(d["n"].sum() / d["exposition"].sum())
    app = lgb.Dataset(X[~val], d.loc[~val, "n"], init_score=np.log(d.loc[~val, "exposition"]) + base)
    ref = lgb.Dataset(X[val], d.loc[val, "n"], init_score=np.log(d.loc[val, "exposition"]) + base, reference=app)
    m = lgb.train(p, app, 2000, valid_sets=[ref], callbacks=[lgb.early_stopping(50, verbose=False)])
    return m, base


def predire_lgbm(m, base, d):
    X = d[X_ML].copy()
    X[["marque", "carburant", "region"]] = X[["marque", "carburant", "region"]].astype("category")
    return np.exp(m.predict(X, raw_score=True) + base)


def deviance_poisson(y, mu, expo):
    """Déviance moyenne par contrat, en 1/100 : plus c'est bas, mieux c'est."""
    mu = mu * expo
    return 200 * np.mean(mu - y + np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0))


def gini(charge, score, expo):
    """Part de la charge concentrée sur les profils jugés risqués (0 = aucun tri, 1 = tri parfait)."""
    # Les ex aequo sont regroupés : sans cela, un tarif unique aurait un Gini non nul par pur effet d'ordre.
    t = pd.DataFrame({"s": np.round(score, 10), "e": np.asarray(expo), "c": np.asarray(charge)}).groupby("s").sum()
    x = np.r_[0, t["e"].cumsum()] / t["e"].sum()
    y = np.r_[0, t["c"].cumsum()] / t["c"].sum()
    return 1 - np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]))


def validation_croisee(d):
    """Chaque contrat reçoit une prédiction de modèles qui ne l'ont jamais vu."""
    oof = pd.DataFrame(index=d.index, columns=["f_moyenne", "f_glm", "f_lgbm", "c_glm", "c_moyen", "surcharge"], dtype=float)
    lignes = []
    for k, (a, t) in enumerate(GroupKFold(C.N_BLOCS).split(d, groups=d["groupe"]), 1):
        A, T = d.iloc[a], d.iloc[t]
        f, c = glm_frequence(A), glm_cout(A)
        m, base = lgbm_frequence(A)
        idx = d.index[t]
        oof.loc[idx, "f_moyenne"] = A["n"].sum() / A["exposition"].sum()
        oof.loc[idx, "f_glm"] = np.asarray(f.predict(matrice(T, C.VARIABLES), offset=np.zeros(len(T))))
        oof.loc[idx, "f_lgbm"] = predire_lgbm(m, base, T)
        oof.loc[idx, "c_glm"] = np.asarray(c.predict(matrice(T, C.VARIABLES_COUT)))
        oof.loc[idx, "c_moyen"] = A["charge_ecretee"].sum() / A["nb_sinistres"].sum()
        # Coefficient qui remet la prime pure à l'équilibre, sinistres graves compris (calculé sur A seulement)
        brut = np.asarray(f.predict(matrice(A, C.VARIABLES), offset=np.zeros(len(A)))) * np.asarray(c.predict(matrice(A, C.VARIABLES_COUT)))
        oof.loc[idx, "surcharge"] = A["charge"].sum() / (brut * A["exposition"]).sum()
        for nom in ("f_moyenne", "f_glm", "f_lgbm"):
            p = oof.loc[idx, nom].to_numpy()
            lignes.append({"bloc": k, "modele": nom, "deviance": deviance_poisson(T["n"].to_numpy(), p, T["exposition"].to_numpy()),
                           "gini": gini(T["n"], p, T["exposition"]), "predit_sur_observe": (p * T["exposition"]).sum() / T["n"].sum()})
        print(f"bloc {k} : {m.best_iteration} arbres")
    return oof, pd.DataFrame(lignes)


def coefficients(modele, variables, d):
    ic = modele.conf_int()
    lignes = [{"critere": "constante", "modalite": "", "coefficient": np.exp(modele.params["const"]),
               "ic_bas": np.exp(ic.loc["const", 0]), "ic_haut": np.exp(ic.loc["const", 1]), "p_valeur": np.nan}]
    for v in variables:
        for mod in d[v].cat.categories:
            nom = f"{v}_{mod}"
            ref = nom not in modele.params.index
            lignes.append({"critere": v, "modalite": mod, "coefficient": 1.0 if ref else np.exp(modele.params[nom]),
                           "ic_bas": np.nan if ref else np.exp(ic.loc[nom, 0]), "ic_haut": np.nan if ref else np.exp(ic.loc[nom, 1]),
                           "p_valeur": np.nan if ref else modele.pvalues[nom]})
    return pd.DataFrame(lignes)


def deciles(d, prime, charge, k=10):
    """Regroupe les contrats du moins cher au plus cher, à exposition égale."""
    o = np.argsort(prime.to_numpy(), kind="stable")
    cum = np.cumsum(d["exposition"].to_numpy()[o]) / d["exposition"].sum()
    dec = np.empty(len(d), int)
    dec[o] = np.minimum((cum * k).astype(int), k - 1) + 1
    t = pd.DataFrame({"decile": dec, "exposition": d["exposition"], "charge": charge, "prevu": prime * d["exposition"]}).groupby("decile").sum()
    return pd.DataFrame({"prime_prevue": t["prevu"] / t["exposition"], "prime_observee": t["charge"] / t["exposition"]}).reset_index()


def main():
    d = charger()
    print(len(d), "contrats,", d["groupe"].nunique(), "profils distincts")
    ecrete = d["charge_ecretee"].sum()
    print(f"charge {d['charge'].sum():,.0f}, écrêtée {ecrete:,.0f}, excédent {1 - ecrete / d['charge'].sum():.1%}")

    oof, cv = validation_croisee(d)
    cv.to_csv(C.PROCESSED / "20_validation_croisee.csv", index=False)
    print(cv.groupby("modele")[["deviance", "gini", "predit_sur_observe"]].mean().round(4))
    print(cv.pivot(index="bloc", columns="modele", values="deviance").round(3))

    # Primes pures hors échantillon
    d["prime_uniforme"] = d["charge"].sum() / d["exposition"].sum()
    d["prime_glm"] = oof["f_glm"] * oof["c_glm"] * oof["surcharge"]
    d["freq_glm"], d["freq_lgbm"], d["cout_glm"] = oof["f_glm"], oof["f_lgbm"], oof["c_glm"]
    print("Prime GLM totale / charge observée :", (d["prime_glm"] * d["exposition"]).sum() / d["charge"].sum())
    d["cible"] = d["charge_ecretee"] * d["charge"].sum() / ecrete  # excédent réparti proportionnellement
    deciles(d, d["prime_glm"], d["cible"]).to_csv(C.PROCESSED / "21_deciles.csv", index=False)
    print(deciles(d, d["prime_glm"], d["cible"]).round(1).to_string())
    # Modèle de coût : apporte-t-il quelque chose ?
    s = d["nb_sinistres"] > 0
    obs, w = d.loc[s, "charge_ecretee"] / d.loc[s, "nb_sinistres"], d.loc[s, "nb_sinistres"]
    dg = lambda mu: 2 * np.average((obs - mu) / mu - np.log(obs / mu), weights=w)
    cout = pd.DataFrame([{"modele": "coût moyen unique", "deviance_gamma": dg(oof.loc[s, "c_moyen"])},
                         {"modele": "GLM Gamma", "deviance_gamma": dg(oof.loc[s, "c_glm"])}])
    cout.to_csv(C.PROCESSED / "22_evaluation_cout.csv", index=False)
    print(cout.round(4))
    g = pd.DataFrame([{"prime": n, "gini_charge_ecretee": gini(d["charge_ecretee"], d[p], d["exposition"])}
                      for n, p in (("Uniforme", "prime_uniforme"), ("GLM", "prime_glm"))])
    g.to_csv(C.PROCESSED / "28_gini_prime.csv", index=False)
    print(g)

    # Tarif final : modèles ajustés sur tout le portefeuille
    f, c = glm_frequence(d), glm_cout(d)
    cf, cc = coefficients(f, C.VARIABLES, d), coefficients(c, C.VARIABLES_COUT, d)
    cf.to_csv(C.PROCESSED / "23_coefficients_frequence.csv", index=False)
    cc.to_csv(C.PROCESSED / "24_coefficients_cout.csv", index=False)
    print("dispersion Poisson (Pearson/ddl) agrégée :", f.pearson_chi2 / f.df_resid)
    print(cf.round(3).to_string()); print(cc.round(3).to_string())
    X1, X2 = matrice(d, C.VARIABLES), matrice(d, C.VARIABLES_COUT)
    brut = np.asarray(f.predict(X1, offset=np.zeros(len(d)))) * np.asarray(c.predict(X2))
    surcharge = d["charge"].sum() / (brut * d["exposition"]).sum()
    pd.DataFrame([{"parametre": "surcharge_equilibre", "valeur": surcharge}, {"parametre": "ratio_cible", "valeur": C.RATIO_CIBLE},
                  {"parametre": "seuil_grave", "valeur": C.SEUIL_GRAVE}]).to_csv(C.PROCESSED / "25_parametres_tarif.csv", index=False)
    print("surcharge", surcharge)

    # Importance des variables du boosting
    m, _ = lgbm_frequence(d)
    pd.DataFrame({"variable": X_ML, "gain": m.feature_importance("gain") / m.feature_importance("gain").sum()})\
        .sort_values("gain", ascending=False).to_csv(C.PROCESSED / "26_importance_boosting.csv", index=False)

    # Effet commercial : l'assureur à tarif unique face à un concurrent qui segmente
    unif = d["prime_uniforme"]
    lignes = []
    for ecart in (0, 0.05, 0.10, 0.20):  # le client part si le concurrent est moins cher d'au moins « écart »
        part = d["prime_glm"] < unif * (1 - ecart)
        for nom, masque, prime in (("Tarif unique", ~part, unif), ("Concurrent segmenté", part, d["prime_glm"])):
            e, pr, ch = d.loc[masque, "exposition"].sum(), (prime * d["exposition"])[masque].sum() / C.RATIO_CIBLE, d.loc[masque, "cible"].sum()
            lignes.append({"seuil_depart": ecart, "assureur": nom, "part_marche": e / d["exposition"].sum(), "primes": pr, "charge": ch,
                           "ratio_sp": ch / pr})
    sim = pd.DataFrame(lignes)
    sim.to_csv(C.PROCESSED / "27_simulation_concurrence.csv", index=False)
    print(sim.round(3).to_string())

    d.drop(columns=["groupe"]).to_pickle(C.RACINE / "data" / "predictions.pkl")


if __name__ == "__main__":
    main()
