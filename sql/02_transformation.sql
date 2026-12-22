-- L'exposition est la durée d'observation, en années. 1 224 contrats dépassent un an :
-- on les ramène à 1, comme dans l'étude de référence de Noll, Salzmann et Wüthrich (2020).
INSERT INTO contrats
SELECT CAST(IDpol AS INTEGER), CAST(ClaimNb AS INTEGER), MIN(CAST(Exposure AS REAL), 1.0), VehPower, VehAge, DrivAge,
       BonusMalus, VehBrand, CASE VehGas WHEN 'Regular' THEN 'Essence' ELSE 'Diesel' END, Area, Density, Region,
       CASE WHEN DrivAge <= 20 THEN '18-20' WHEN DrivAge <= 25 THEN '21-25' WHEN DrivAge <= 30 THEN '26-30'
            WHEN DrivAge <= 40 THEN '31-40' WHEN DrivAge <= 50 THEN '41-50' WHEN DrivAge <= 70 THEN '51-70' ELSE '71+' END,
       CASE WHEN BonusMalus = 50 THEN '50' WHEN BonusMalus <= 60 THEN '51-60' WHEN BonusMalus <= 75 THEN '61-75'
            WHEN BonusMalus <= 100 THEN '76-100' ELSE 'plus de 100' END,
       CASE WHEN VehAge = 0 THEN '00' WHEN VehAge <= 4 THEN '01-04' WHEN VehAge <= 10 THEN '05-10' ELSE '11+' END,
       CASE WHEN VehPower >= 9 THEN '09+' ELSE printf('%02d', VehPower) END
FROM src_contrats;

INSERT INTO sinistres (id_contrat, montant)
SELECT CAST(IDpol AS INTEGER), ClaimAmount FROM src_sinistres ORDER BY rowid;
CREATE INDEX ix_sinistres_contrat ON sinistres (id_contrat);

-- Une ligne par contrat, avec sa charge totale et sa charge écrêtée à 50 000 € par sinistre
CREATE VIEW v_contrats AS
SELECT c.*, COALESCE(s.charge, 0) AS charge, COALESCE(s.charge_ecretee, 0) AS charge_ecretee
FROM contrats c
LEFT JOIN (SELECT id_contrat, SUM(montant) AS charge, SUM(MIN(montant, 50000.0)) AS charge_ecretee
           FROM sinistres GROUP BY id_contrat) s USING (id_contrat);
