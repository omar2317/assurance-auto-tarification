-- Trois indicateurs structurent toute l'analyse :
--   fréquence   = nombre de sinistres / exposition
--   coût moyen  = charge / nombre de sinistres
--   prime pure  = charge / exposition = fréquence x coût moyen

-- @01_portefeuille : Quel est le profil global du portefeuille ?
SELECT COUNT(*) AS contrats, ROUND(SUM(exposition), 1) AS annees_assurance, SUM(nb_sinistres) AS sinistres,
       SUM(nb_sinistres) / SUM(exposition) AS frequence, SUM(charge) / SUM(nb_sinistres) AS cout_moyen,
       SUM(charge) / SUM(exposition) AS prime_pure, ROUND(SUM(charge), 2) AS charge,
       AVG(nb_sinistres = 0) AS part_sans_sinistre
FROM v_contrats;

-- @02_segments : Comment le risque varie-t-il selon chaque critère ?
WITH s AS (
    SELECT 'classe_age' AS critere, classe_age AS modalite, * FROM v_contrats
    UNION ALL SELECT 'classe_bonus', classe_bonus, * FROM v_contrats
    UNION ALL SELECT 'classe_vehicule', classe_vehicule, * FROM v_contrats
    UNION ALL SELECT 'classe_puissance', classe_puissance, * FROM v_contrats
    UNION ALL SELECT 'marque', marque, * FROM v_contrats
    UNION ALL SELECT 'carburant', carburant, * FROM v_contrats
    UNION ALL SELECT 'zone', zone, * FROM v_contrats
    UNION ALL SELECT 'region', region, * FROM v_contrats
),
a AS (
    SELECT critere, modalite, COUNT(*) AS contrats, SUM(exposition) AS exposition, SUM(nb_sinistres) AS sinistres,
           SUM(charge) AS charge, SUM(charge_ecretee) AS charge_ecretee
    FROM s GROUP BY critere, modalite
)
SELECT critere, modalite, contrats, ROUND(exposition, 1) AS exposition, sinistres, sinistres / exposition AS frequence,
       charge / sinistres AS cout_moyen, charge / exposition AS prime_pure,
       charge_ecretee / exposition AS prime_pure_ecretee,
       (sinistres / exposition) / (SUM(sinistres) OVER w / SUM(exposition) OVER w) AS indice_frequence
FROM a WINDOW w AS (PARTITION BY critere) ORDER BY critere, modalite;

-- @03_sinistres_graves : Quel poids ont les sinistres graves ?
WITH t AS (
    SELECT montant, CASE WHEN montant <= 1000 THEN '1. Jusqu''à 1 000 €' WHEN montant <= 5000 THEN '2. 1 000 à 5 000 €'
           WHEN montant <= 50000 THEN '3. 5 000 à 50 000 €' ELSE '4. Plus de 50 000 €' END AS tranche
    FROM sinistres
)
SELECT tranche, COUNT(*) AS sinistres, ROUND(SUM(montant), 2) AS charge,
       1.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS part_nombre, SUM(montant) / SUM(SUM(montant)) OVER () AS part_charge
FROM t GROUP BY tranche ORDER BY tranche;

-- @04_plus_gros_sinistres : Les dix plus gros sinistres
SELECT RANK() OVER (ORDER BY montant DESC) AS rang, ROUND(montant, 2) AS montant,
       SUM(montant) OVER (ORDER BY montant DESC) / (SELECT SUM(montant) FROM sinistres) AS part_cumulee
FROM sinistres ORDER BY montant DESC LIMIT 10;

-- @05_montants_repetes : Pourquoi certains montants reviennent-ils des milliers de fois ?
-- Ce sont les forfaits de la convention IRSA entre assureurs français.
SELECT ROUND(montant, 2) AS montant, COUNT(*) AS sinistres, 1.0 * COUNT(*) / (SELECT COUNT(*) FROM sinistres) AS part
FROM sinistres GROUP BY ROUND(montant, 2) ORDER BY sinistres DESC LIMIT 5;

-- @06_age_et_bonus : Le bonus-malus masque-t-il l'effet de l'âge ?
SELECT classe_age, classe_bonus, COUNT(*) AS contrats, ROUND(SUM(exposition), 1) AS exposition,
       SUM(nb_sinistres) / SUM(exposition) AS frequence
FROM contrats GROUP BY classe_age, classe_bonus HAVING SUM(exposition) >= 500 ORDER BY classe_age, classe_bonus;

-- @07_contrats_atypiques : Quels contrats ont une sinistralité anormale ?
SELECT id_contrat, nb_sinistres, exposition, age_conducteur, bonus_malus, marque, densite, region
FROM contrats WHERE nb_sinistres > 4 ORDER BY nb_sinistres DESC;

-- @08_exposition : La durée d'observation change-t-elle la fréquence apparente ?
SELECT CASE WHEN exposition < 0.25 THEN '1. Moins de 3 mois' WHEN exposition < 0.5 THEN '2. 3 à 6 mois'
            WHEN exposition < 1 THEN '3. 6 à 12 mois' ELSE '4. Un an' END AS duree,
       COUNT(*) AS contrats, SUM(nb_sinistres) / SUM(exposition) AS frequence
FROM contrats GROUP BY duree ORDER BY duree;
