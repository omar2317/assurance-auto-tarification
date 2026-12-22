-- SQLite. Deux tables : un contrat par ligne, un sinistre par ligne.
DROP VIEW  IF EXISTS v_contrats;
DROP TABLE IF EXISTS sinistres;
DROP TABLE IF EXISTS contrats;

CREATE TABLE contrats (
    id_contrat       INTEGER PRIMARY KEY,
    nb_sinistres     INTEGER NOT NULL CHECK (nb_sinistres >= 0),
    exposition       REAL    NOT NULL CHECK (exposition > 0 AND exposition <= 1),
    puissance        INTEGER NOT NULL,
    age_vehicule     INTEGER NOT NULL,
    age_conducteur   INTEGER NOT NULL CHECK (age_conducteur >= 18),
    bonus_malus      INTEGER NOT NULL CHECK (bonus_malus BETWEEN 50 AND 350),
    marque           TEXT NOT NULL,
    carburant        TEXT NOT NULL,
    zone             TEXT NOT NULL,
    densite          INTEGER NOT NULL,
    region           TEXT NOT NULL,
    classe_age       TEXT NOT NULL,
    classe_bonus     TEXT NOT NULL,
    classe_vehicule  TEXT NOT NULL,
    classe_puissance TEXT NOT NULL
);
CREATE TABLE sinistres (
    id_sinistre INTEGER PRIMARY KEY,
    id_contrat  INTEGER NOT NULL REFERENCES contrats (id_contrat),
    montant     REAL NOT NULL CHECK (montant > 0)
);
