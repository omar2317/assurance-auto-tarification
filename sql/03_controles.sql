SELECT 'Contrats' AS controle, (SELECT COUNT(*) FROM contrats) AS valeur, 677991 AS attendu
UNION ALL SELECT 'Sinistres', (SELECT COUNT(*) FROM sinistres), 26444
UNION ALL SELECT 'Somme de nb_sinistres', (SELECT SUM(nb_sinistres) FROM contrats), 26444
UNION ALL SELECT 'Sinistres sans contrat',
    (SELECT COUNT(*) FROM sinistres s LEFT JOIN contrats c USING (id_contrat) WHERE c.id_contrat IS NULL), 0
UNION ALL SELECT 'Contrats dont le nombre de sinistres diffère du détail',
    (SELECT COUNT(*) FROM contrats c LEFT JOIN (SELECT id_contrat, COUNT(*) AS n FROM sinistres GROUP BY id_contrat) s USING (id_contrat)
     WHERE c.nb_sinistres <> COALESCE(s.n, 0)), 0
UNION ALL SELECT 'Expositions ramenées à un an', (SELECT COUNT(*) FROM src_contrats WHERE Exposure > 1), 1224;
