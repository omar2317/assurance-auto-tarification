"""Tarificateur Excel et source Power BI : python src/excel.py"""
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.table import Table, TableStyleInfo
import config as C

ENTETE, SAISIE = PatternFill("solid", fgColor="0F4A96"), PatternFill("solid", fgColor="FFFF00")
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
lire = lambda n: pd.read_csv(C.PROCESSED / f"{n}.csv", dtype={"modalite": str})


def titre(ws, t, s=""):
    ws["A1"], ws["A2"] = t, s
    ws["A1"].font, ws["A2"].font = F(size=16, bold=True, color="0F4A96"), F(italic=True, color="666666")
    ws.sheet_view.showGridLines = False


def entetes(ws, r, noms):
    for j, n in enumerate(noms, 1):
        c = ws.cell(r, j, n)
        c.font, c.fill = F(bold=True, color="FFFFFF"), ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def mettre(ws, ref, v, fmt=None, font=None):
    c = ws[ref]
    c.value, c.font = v, font or F()
    if fmt:
        c.number_format = fmt
    return c


def finir(wb, chemin):
    chemin.parent.mkdir(exist_ok=True)
    for ws in wb:
        ws.page_setup.orientation, ws.page_setup.fitToHeight = "landscape", 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        for ligne in ws.iter_rows():
            for c in ligne:
                if c.value is not None and c.font.name != "Arial":
                    c.font = F()
    wb.save(chemin)


def tarificateur():
    cf, cc = lire("23_coefficients_frequence"), lire("24_coefficients_cout")
    par = lire("25_parametres_tarif").set_index("parametre")["valeur"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Lisez-moi"
    titre(ws, "Tarificateur auto : prime de responsabilité civile")
    for i, (a, b) in enumerate([
        ("Usage", "Dans « Tarificateur », choisissez un profil dans les cellules jaunes. La prime se calcule toute seule."),
        ("Calcul", "Fréquence = base × coefficients. Coût moyen = base × coefficients. Prime pure = fréquence × coût moyen × coefficient d'équilibre."),
        ("Équilibre", "Ce coefficient répartit sur tous les contrats la part des sinistres au-delà de 50 000 €."),
        ("Prime commerciale", "Prime pure / ratio sinistres sur primes visé. Le ratio de 75 % est une hypothèse, modifiable en jaune."),
        ("Coefficients", "Estimés par les modèles GLM (src/modelisation.py). Base 1 = modalité de référence."),
        ("Segments", "Fréquence, coût moyen et prime pure observés dans le portefeuille."),
        ("Contrôles", "Trois profils calculés en Python, comparés au même calcul fait en formules."),
        ("Limite", "Outil pédagogique, sur des données anciennes. Il ne donne pas un tarif utilisable commercialement."),
    ], 3):
        ws.cell(i, 1, a).font = F(bold=True)
        ws.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 20, 105

    # Coefficients : une clé « critère|modalité » permet une recherche simple
    wc = wb.create_sheet("Coefficients")
    titre(wc, "Coefficients des modèles", "Un coefficient de 1,20 signifie : 20 % de plus que la modalité de référence, toutes choses égales par ailleurs.")
    entetes(wc, 4, ["Clé", "Critère", "Modalité", "Fréquence", "IC 95 % bas", "IC 95 % haut", "Coût moyen", "IC 95 % bas", "IC 95 % haut"])
    cout = cc.set_index(["critere", "modalite"])
    plages, r = {}, 5
    for v in C.VARIABLES:
        debut = r
        for x in cf[cf["critere"] == v].sort_values("modalite").itertuples():
            y = cout.loc[(v, x.modalite)] if v in C.VARIABLES_COUT else None
            vals = [f"{v}|{x.modalite}", C.LIBELLES[v], x.modalite, x.coefficient, x.ic_bas, x.ic_haut,
                    1 if y is None else y["coefficient"], None if y is None else y["ic_bas"], None if y is None else y["ic_haut"]]
            for j, val in enumerate(vals, 1):
                c = wc.cell(r, j, None if isinstance(val, float) and np.isnan(val) else val)
                if j >= 4:
                    c.number_format, c.font = "0.000", F(color="0000FF")
                if j == 3:
                    c.number_format = "@"
            r += 1
        plages[v] = (debut, r - 1)
    fin = r - 1
    wc.freeze_panes = "D5"
    for col, w in zip("ABCDEFGHI", (34, 22, 28, 12, 12, 12, 12, 12, 12)):
        wc.column_dimensions[col].width = w

    # Tarificateur
    wt = wb.create_sheet("Tarificateur", 1)
    titre(wt, "Calculer une prime", "Choisissez le profil dans les cellules jaunes.")
    entetes(wt, 4, ["Critère", "Profil", "Coef. fréquence", "Coef. coût"])
    for i, v in enumerate(C.VARIABLES, 5):
        a, b = plages[v]
        mettre(wt, f"A{i}", C.LIBELLES[v])
        mettre(wt, f"B{i}", C.REFERENCES[v], "@", F(bold=True, color="0000FF")).fill = SAISIE
        dv = DataValidation(type="list", formula1=f"=Coefficients!$C${a}:$C${b}", allow_blank=False)
        wt.add_data_validation(dv)
        dv.add(f"B{i}")
        for col, src in (("C", "D"), ("D", "G")):
            mettre(wt, f"{col}{i}", f'=INDEX(Coefficients!${src}$5:${src}${fin},MATCH("{v}|"&$B{i},Coefficients!$A$5:$A${fin},0))', "0.000")
    base = lambda t: float(t.loc[t["critere"] == "constante", "coefficient"].iloc[0])
    entetes(wt, 14, ["Calcul", "Valeur"])
    for i, (a, f, fmt, jaune, bleu) in enumerate([
        ("Fréquence de base (profil de référence)", base(cf), "0.00%", False, True),
        ("Coût moyen de base (profil de référence)", base(cc), '#,##0.00 "€"', False, True),
        ("Coefficient d'équilibre", float(par["surcharge_equilibre"]), "0.000", False, True),
        ("Ratio sinistres / primes visé (hypothèse)", float(par["ratio_cible"]), "0%", True, True),
        ("Fréquence annuelle de sinistres", "=B15*PRODUCT(C5:C12)", "0.00%", False, False),
        ("Coût moyen d'un sinistre (écrêté)", "=B16*PRODUCT(D5:D12)", '#,##0.00 "€"', False, False),
        ("Prime pure annuelle", "=B19*B20*B17", '#,##0.00 "€"', False, False),
        ("Prime commerciale hors taxes", "=IF(B18=0,0,B21/B18)", '#,##0.00 "€"', False, False),
    ], 15):
        mettre(wt, f"A{i}", a, font=F(bold=i >= 21))
        c = mettre(wt, f"B{i}", f, fmt, F(bold=i >= 21, color="0000FF" if bleu else "000000"))
        if jaune:
            c.fill = SAISIE
    for col, w in zip("ABCD", (44, 28, 17, 14)):
        wt.column_dimensions[col].width = w

    # Segments
    wg = wb.create_sheet("Segments")
    titre(wg, "Sinistralité observée par segment", "Exposition en années d'assurance. Prime pure écrêtée : sinistres plafonnés à 50 000 €.")
    sg = lire("02_segments")
    entetes(wg, 4, ["Critère", "Modalité", "Contrats", "Exposition", "Sinistres", "Fréquence", "Prime pure", "Prime pure écrêtée", "Coût moyen"])
    for i, x in enumerate(sg.itertuples(), 5):
        for col, v, fm in (("A", C.LIBELLES[x.critere], None), ("B", x.modalite, "@"), ("C", x.contrats, "#,##0"), ("D", x.exposition, "#,##0"),
                           ("E", x.sinistres, "#,##0"), ("F", f"=E{i}/D{i}", "0.00%"), ("G", x.prime_pure, '#,##0 "€"'),
                           ("H", x.prime_pure_ecretee, '#,##0 "€"'), ("I", x.cout_moyen, '#,##0 "€"')):
            mettre(wg, f"{col}{i}", v, fm)
    wg.auto_filter.ref = f"A4:I{4 + len(sg)}"
    wg.freeze_panes = "C5"
    for col, w in zip("ABCDEFGHI", (22, 28, 12, 12, 11, 11, 12, 14, 12)):
        wg.column_dimensions[col].width = w

    # Contrôles : même calcul, une fois en Python, une fois en formules
    wq = wb.create_sheet("Contrôles")
    titre(wq, "Contrôles", "Le classeur doit retrouver les primes pures calculées en Python.")
    entetes(wq, 4, [*[C.LIBELLES[v] for v in C.VARIABLES], "Prime pure (formules)", "Prime pure (Python)", "Statut"])
    profils = [C.REFERENCES, {**C.REFERENCES, "classe_age": "18-20", "classe_bonus": "76-100", "zone": "E", "region": "Ile-de-France"},
               {**C.REFERENCES, "classe_age": "51-70", "classe_vehicule": "11+", "zone": "A", "carburant": "Diesel", "marque": "B12"}]
    kf, kc = cf.set_index(["critere", "modalite"])["coefficient"], cout["coefficient"]
    for i, p in enumerate(profils, 5):
        py = base(cf) * base(cc) * float(par["surcharge_equilibre"])
        fo = "=Tarificateur!$B$15*Tarificateur!$B$16*Tarificateur!$B$17"
        for j, v in enumerate(C.VARIABLES, 1):
            mettre(wq, f"{L(j)}{i}", p[v], "@")
            py *= kf[(v, p[v])] * (kc[(v, p[v])] if v in C.VARIABLES_COUT else 1)
            for src in "DG":
                fo += f'*INDEX(Coefficients!${src}$5:${src}${fin},MATCH("{v}|"&{L(j)}{i},Coefficients!$A$5:$A${fin},0))'
        mettre(wq, f"I{i}", fo, '#,##0.00 "€"')
        mettre(wq, f"J{i}", py, '#,##0.00 "€"', F(color="0000FF"))
        mettre(wq, f"K{i}", f'=IF(ABS(I{i}-J{i})<0.01,"OK","À vérifier")', font=F(bold=True))
    wq.row_dimensions[4].height = 30
    for j in range(1, 12):
        wq.column_dimensions[L(j)].width = 17
    finir(wb, C.RACINE / "excel" / "tarificateur_auto.xlsx")


def source_powerbi():
    """678 000 contrats résumés par segment : le fichier reste léger et les ratios restent exacts."""
    d = pd.read_pickle(C.RACINE / "data" / "predictions.pkl")
    d["prime_prevue"] = d["prime_glm"] * d["exposition"]
    d["sinistres_prevus"] = d["freq_glm"] * d["exposition"]
    cles = ["classe_age", "classe_bonus", "classe_vehicule", "zone", "region", "carburant"]
    f = d.groupby(cles, observed=True).agg(contrats=("id_contrat", "size"), exposition=("exposition", "sum"), sinistres=("nb_sinistres", "sum"),
                                           charge=("charge", "sum"), charge_ecretee=("charge_ecretee", "sum"),
                                           sinistres_prevus=("sinistres_prevus", "sum"), prime_prevue=("prime_prevue", "sum")).reset_index()
    co = lire("23_coefficients_frequence").iloc[1:]
    co["critere"] = co["critere"].map(C.LIBELLES)
    tables = {"fait_portefeuille": f, "coefficients": co, "deciles": lire("21_deciles"), "concurrence": lire("27_simulation_concurrence"),
              "sinistres_graves": lire("03_sinistres_graves"), "validation": lire("20_validation_croisee")}
    wb = Workbook()
    wb.remove(wb.active)
    for nom, t in tables.items():
        ws = wb.create_sheet(nom)
        ws.append(list(t.columns))
        for r in t.itertuples(index=False):
            ws.append([None if isinstance(v, float) and np.isnan(v) else v for v in r])
        o = Table(displayName=nom, ref=f"A1:{L(t.shape[1])}{len(t) + 1}")
        o.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
        ws.add_table(o)
        for j in range(1, t.shape[1] + 1):
            ws.column_dimensions[L(j)].width = 18
    finir(wb, C.RACINE / "powerbi" / "donnees_powerbi.xlsx")
    print(len(f), "segments ; prime prévue / charge :", f["prime_prevue"].sum() / f["charge"].sum())


if __name__ == "__main__":
    tarificateur()
    source_powerbi()
