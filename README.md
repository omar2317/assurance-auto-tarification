# 🚗 Assurance auto en France : sinistralité et tarification du risque

**Quels assurés coûtent le plus cher, et quelle prime faut-il demander pour rester à l'équilibre ?**

`SQL` · `Python` · `Power BI` · `Excel` · `GLM Poisson et Gamma` · `Gradient boosting`

677 991 contrats · 26 444 sinistres · 59,9 M€ de charge

## L'essentiel

1. **Le bonus-malus est le critère le plus informatif.** À profil égal, un conducteur au-delà de 100 a 7,7 fois plus de sinistres qu'un conducteur à 50.
2. **0,3 % des sinistres représentent 30 % de la charge.** Il faut les mutualiser, sinon le tarif suit le hasard.
3. **Le tarif trie bien les risques :** les 10 % de profils les plus risqués coûtent 437 € par an, les 10 % les moins risqués 76 €.
4. **Un tarif unique est dangereux.** Face à un concurrent qui segmente, l'assureur garde les mauvais risques : son ratio sinistres / primes simulé atteint 121 %.

## Le tableau de bord Power BI

![Tableau de bord Power BI : sinistralité et tarification](reports/figures/tableau_de_bord.png)

Fichier à télécharger : [`Tarification_auto.pbix`](powerbi/Tarification_auto.pbix). Les mesures sont expliquées dans [`MESURES_DAX.md`](powerbi/MESURES_DAX.md).

## La qualité du tarif

![Prime prévue et charge observée par décile](reports/figures/01_calibration.png)

## L'impact pour l'entreprise

![Ratio sinistres sur primes simulé](reports/figures/03_concurrence.png)

| Un client part chez le concurrent s'il gagne au moins... | S/P de l'assureur à tarif unique | S/P du concurrent segmenté |
|---|---|---|
| 0 % | 132 % | 74 % |
| 5 % | 127 % | 74 % |
| 10 % | 121 % | 75 % |
| 20 % | 111 % | 74 % |

S/P : sinistres / primes. Les deux assureurs visent 75 %. Les données ne contiennent pas de prime réelle : cette simulation **illustre un mécanisme**, l'antisélection. Elle ne mesure pas un gain.

## Trois résultats à retenir

### 1. Un coefficient ne se lit jamais seul
![Effet de l'âge, observé et ajusté](reports/figures/02_age_bonus.png)

Les 21-25 ans ont 1,7 fois plus de sinistres que les 41-50 ans. Pourtant leur coefficient n'est que de 0,74, car le bonus-malus contient déjà l'information. À 100, un jeune débute, tandis qu'un quadragénaire a souvent eu des accidents.

### 2. Les sinistres graves dominent la charge
![Poids des sinistres graves](reports/figures/04_sinistres_graves.png)

Chaque sinistre est plafonné à 50 000 € pour estimer les coûts. L'excédent, 22,6 % de la charge, est réparti sur tous les contrats.

### 3. Le meilleur modèle n'est pas toujours celui qu'on retient

| Modèle de fréquence (validation croisée, 5 blocs) | Déviance de Poisson | Gini |
|---|---|---|
| Fréquence unique | 25,27 | 0,000 |
| **GLM Poisson (retenu)** | 24,08 | 0,292 |
| Gradient boosting | **23,65** | **0,328** |

Déviance : plus bas = mieux. Gini : plus haut = meilleur tri. Le boosting prédit mieux dans les cinq blocs. Le GLM est retenu car sa grille de coefficients est lisible, explicable et facile à contrôler. L'écart indique qu'il reste des interactions à lui ajouter.

## Méthode

1. **SQL :** modèle relationnel, classes tarifaires, six contrôles bloquants, huit analyses.
2. **Fréquence :** GLM de Poisson avec exposition en offset, intervalles quasi-Poisson.
3. **Coût :** GLM Gamma sur les montants écrêtés.
4. **Évaluation :** validation croisée. Les contrats au profil identique restent dans le même bloc, pour éviter une fuite d'information.
5. **Tarif :** prime pure = fréquence × coût moyen × coefficient d'équilibre.
6. **Restitution :** tarificateur Excel et tableau de bord Power BI.

```
├── data/raw/          Données sources, compressées
├── data/processed/    Résultats des requêtes et des modèles
├── sql/               Schéma, transformation, contrôles, analyses
├── notebooks/         Analyse complète commentée
├── src/               Base, modèles, graphiques, Excel
├── excel/             Tarificateur : choisir un profil, obtenir la prime
├── powerbi/           Tableau de bord, données, mesures DAX
├── reports/figures/   Graphiques
└── tests/             Tests automatiques
```

## Reproduire le projet

```bash
pip install -r requirements.txt
python src/construire_base.py   # base SQLite et contrôles
python src/modelisation.py      # modèles et validation croisée (1 à 3 minutes)
python src/graphiques.py
python src/excel.py
pytest
```

Ouvrir une fois le tarificateur dans Excel après `excel.py` pour calculer les formules. Le résultat du boosting peut varier légèrement selon la version de LightGBM.

## Limites

- **Pas de prime dans les données :** la rentabilité réelle ne peut pas être mesurée.
- **Contrats courts :** leur fréquence apparente est plus élevée (14,0 % sous trois mois, 5,5 % sur un an). L'hypothèse d'un risque proportionnel au temps n'est qu'approchée.
- **Bonus-malus :** en France, il s'applique selon une règle réglementaire. Un tarif réel le séparerait de la prime de base.
- **Données anciennes :** les régions sont celles d'avant 2016 et les marques sont codées. Ces primes ne sont pas utilisables commercialement.
- 

## Sources

- Données `freMTPL2freq` et `freMTPL2sev`, paquet R [CASdatasets](https://github.com/dutangc/CASdatasets) (C. Dutang et A. Charpentier), licence GPL ≥ 2.
- A. Noll, R. Salzmann, M. V. Wüthrich (2020), *Case Study: French Motor Third-Party Liability Claims*, pour l'exposition plafonnée à un an et le nombre de sinistres plafonné à 4.
