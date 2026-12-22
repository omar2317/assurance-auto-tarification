# Mesures DAX

**Modélisation > Nouvelle mesure**, une à la fois. Si Power BI refuse les virgules, remplacer `,` par `;`.

Règle à retenir : une fréquence ne se **moyenne** pas, elle se recalcule (somme des sinistres / somme des expositions).

```DAX
Nombre de contrats = SUM ( fait_portefeuille[contrats] )
```
```DAX
Total exposition = SUM ( fait_portefeuille[exposition] )
```
```DAX
Nombre de sinistres = SUM ( fait_portefeuille[sinistres] )
```
```DAX
Charge totale = SUM ( fait_portefeuille[charge] )
```
```DAX
Fréquence = DIVIDE ( [Nombre de sinistres], [Total exposition] )
```
```DAX
Coût moyen = DIVIDE ( [Charge totale], [Nombre de sinistres] )
```
```DAX
Prime pure observée = DIVIDE ( [Charge totale], [Total exposition] )
```
```DAX
Prime pure prévue = DIVIDE ( SUM ( fait_portefeuille[prime_prevue] ), [Total exposition] )
```
```DAX
Fréquence prévue = DIVIDE ( SUM ( fait_portefeuille[sinistres_prevus] ), [Total exposition] )
```
```DAX
Indice de fréquence =
DIVIDE ( [Fréquence], CALCULATE ( [Fréquence], ALL ( fait_portefeuille ) ) )
```
```DAX
Part des sinistres graves dans la charge =
CALCULATE ( SUM ( sinistres_graves[part_charge] ), LEFT ( sinistres_graves[tranche], 1 ) = "4" )
```
```DAX
Ratio sinistres sur primes = AVERAGE ( concurrence[ratio_sp] )
```
