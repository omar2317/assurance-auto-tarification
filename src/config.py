"""Paramètres et classes tarifaires, réunis en un seul endroit."""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
RAW, PROCESSED = RACINE / "data" / "raw", RACINE / "data" / "processed"
FIGURES, SQL = RACINE / "reports" / "figures", RACINE / "sql"
BASE = RACINE / "data" / "assurance.db"

SEUIL_GRAVE = 50_000        # euros : au-delà, l'excédent est mutualisé sur tout le portefeuille
MAX_SINISTRES = 4           # plafond du nombre de sinistres par contrat, pour la modélisation
N_BLOCS, GRAINE = 5, 2026
RATIO_CIBLE = 0.75          # hypothèse : 75 % de la prime commerciale sert à payer les sinistres

VARIABLES = ["classe_age", "classe_bonus", "classe_vehicule", "classe_puissance", "marque", "carburant", "zone", "region"]
VARIABLES_COUT = ["classe_age", "classe_vehicule", "classe_bonus", "zone"]
REFERENCES = {"classe_age": "41-50", "classe_bonus": "50", "classe_vehicule": "05-10", "classe_puissance": "06",
              "marque": "B1", "carburant": "Essence", "zone": "C", "region": "Centre"}
LIBELLES = {"classe_age": "Âge du conducteur", "classe_bonus": "Bonus-malus", "classe_vehicule": "Âge du véhicule",
            "classe_puissance": "Puissance", "marque": "Marque (code)", "carburant": "Carburant", "zone": "Zone",
            "region": "Région"}
