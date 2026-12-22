"""Graphiques du rapport : python src/graphiques.py"""
import matplotlib.pyplot as plt
import pandas as pd
import config as C

ENCRE, GRIS, GRILLE, BLEU, ORANGE, ROUGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#ec4647"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": ENCRE, "axes.labelcolor": GRIS,
                     "xtick.color": GRIS, "ytick.color": ENCRE, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": GRILLE, "savefig.dpi": 160, "axes.titleweight": "bold",
                     "axes.titlesize": 13, "axes.titlelocation": "left"})
AGES = ["18-20", "21-25", "26-30", "31-40", "41-50", "51-70", "71+"]


def lire(nom):
    return pd.read_csv(C.PROCESSED / f"{nom}.csv")


def fr(x, n=0):
    return f"{x:,.{n}f}".replace(",", " ").replace(".", ",")


def cadre(ax, titre, sous):
    ax.set_title(titre, pad=24)
    ax.text(0, 1.03, sous, transform=ax.transAxes, color=GRIS)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def calibration():
    d = lire("21_deciles")
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.plot(d["decile"], d["prime_prevue"], color=BLEU, lw=2, label="Prime pure prévue par le GLM")
    ax.plot(d["decile"], d["prime_observee"], color=ORANGE, lw=0, marker="o", ms=8, mec="white", label="Charge réellement observée")
    for i in (0, 9):
        ax.annotate(f"{fr(d['prime_observee'][i])} €", (d["decile"][i], d["prime_observee"][i]), xytext=(0 if i == 0 else 8, -20), textcoords="offset points", ha="center" if i == 0 else "left")
    ax.grid(axis="y", color=GRILLE, lw=.8)
    ax.set_ylim(0, 500)
    ax.set_xlim(.6, 10.9)
    ax.set_xticks(range(1, 11))
    ax.set_xlabel("Contrats classés du moins risqué (1) au plus risqué (10), à exposition égale")
    ax.legend(frameon=False, loc="upper left")
    cadre(ax, "Le tarif distingue bien les bons et les mauvais risques", "Euros par année d'assurance, contrats jamais vus par le modèle, sinistres graves mutualisés")
    return fig


def age_observe_ajuste():
    s = lire("02_segments").query("critere == 'classe_age'").set_index("modalite")["frequence"].loc[AGES]
    g = lire("23_coefficients_frequence").query("critere == 'classe_age'").set_index("modalite")["coefficient"].loc[AGES]
    obs = s / s["41-50"]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    x = range(len(AGES))
    ax.plot(x, obs, color=ORANGE, lw=2, marker="o", ms=8, mec="white", label="Observé, sans correction")
    ax.plot(x, g, color=BLEU, lw=2, marker="s", ms=8, mec="white", label="GLM, à bonus-malus et profil égaux")
    ax.axhline(1, color=GRIS, lw=.8)
    ax.annotate(fr(obs.iloc[0], 1), (0, obs.iloc[0]), xytext=(10, 0), textcoords="offset points", va="center")
    ax.annotate(fr(g.iloc[0], 1), (0, g.iloc[0]), xytext=(0, -18), textcoords="offset points", ha="center")
    ax.set_xticks(x, AGES)
    ax.set_xlabel("Âge du conducteur")
    ax.set_ylim(0, 3.5)
    ax.grid(axis="y", color=GRILLE, lw=.8)
    ax.legend(frameon=False, loc="upper right")
    cadre(ax, "Le bonus-malus porte une grande partie de l'effet de l'âge", "Fréquence de sinistres, base 1 = conducteurs de 41 à 50 ans")
    return fig


def concurrence():
    d = lire("27_simulation_concurrence").query("seuil_depart == 0.1").set_index("assureur")["ratio_sp"]
    noms = ["Tarif unique", "Concurrent segmenté"]
    fig, ax = plt.subplots(figsize=(8.5, 3))
    ax.barh(noms[::-1], [100 * d[n] for n in noms[::-1]], height=.5, color=[BLEU, ROUGE])
    for i, n in enumerate(noms[::-1]):
        ax.text(100 * d[n] + 1.5, i, f"{fr(100 * d[n])} %", va="center")
    ax.axvline(100, color=GRIS, lw=1, ls="--")
    ax.text(100, 1.42, "100 % : les sinistres absorbent toutes les primes", ha="center", color=GRIS, fontsize=9)
    ax.set_xticks([])
    ax.set_xlim(0, 140)
    ax.set_ylim(-.5, 1.65)
    ax.spines["bottom"].set_visible(False)
    cadre(ax, "Sans segmentation, l'assureur garde les mauvais risques et perd de l'argent",
          "Ratio sinistres / primes simulé, départ des clients dès 10 % d'écart de prix")
    return fig


def sinistres_graves():
    d = lire("03_sinistres_graves").iloc[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, col, t in zip(axes, ("part_nombre", "part_charge"), ("Part du nombre de sinistres", "Part de la charge totale")):
        ax.barh(d["tranche"].str[3:], 100 * d[col], height=.6, color=[ROUGE if "Plus" in k else "#b6d5f8" for k in d["tranche"]])
        for i, v in enumerate(d[col]):
            ax.text(100 * v + 1.5, i, f"{fr(100 * v, 1)} %", va="center")
        ax.set_xticks([])
        ax.set_xlim(0, 80)
        ax.tick_params(length=0)
        ax.spines["bottom"].set_visible(False)
        ax.text(0, 1.03, t, transform=ax.transAxes, color=GRIS)
    axes[0].set_title("0,3 % des sinistres représentent 30 % de la charge", pad=24)
    return fig


FIGURES = {"01_calibration": calibration, "02_age_bonus": age_observe_ajuste, "03_concurrence": concurrence, "04_sinistres_graves": sinistres_graves}

if __name__ == "__main__":
    C.FIGURES.mkdir(parents=True, exist_ok=True)
    for nom, f in FIGURES.items():
        fig = f()
        fig.savefig(C.FIGURES / f"{nom}.png", bbox_inches="tight", facecolor="white")
        plt.close(fig)
