# ADR 009 : le seuil d'alerte choisi par le coût

Date : 30/12/2026 · Auteur : Samouh Hajar

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Au seuil actuel (0,3), le modèle en rate 34 sur 136.

Coûts retenus : 10 000 DH par panne ratée, 1 500 DH par fausse alerte (hypothèses du TP).

## Options étudiées
Mesures sur le jeu de test (1 000 relevés, dont 136 pannes) :

| Option | Seuil | Rappel | Précision | Alertes | Pannes ratées | Coût (DH) |
|---|---|---|---|---|---|---|
| 1. Garder le seuil actuel | 0,30 | 0,750 | 0,622 | 164 | 34 | 433 000 |
| 2. Meilleur F1 | 0,35 | 0,721 | 0,649 | 151 | 38 | 459 500 |
| 3. Le moins cher | 0,15 | 0,875 | 0,500 | 238 | 17 | 348 500 |

1. Seuil actuel : moins d'alertes, mais une panne sur quatre est ratée.
2. Meilleur F1 : équilibré, mais il ignore le prix des erreurs.
3. Le moins cher : deux fois moins de pannes ratées, mais plus de fausses alertes.

## Décision
Seuil 0,15 : c'est le moins cher des 19 seuils testés, et il est proche du seuil théorique (0,13).

## Conséquences
- Plus facile : 17 pannes ratées au lieu de 34, et 84 500 DH économisés pour 1 000 relevés.
- Plus difficile : 238 alertes à traiter au lieu de 164, dont la moitié sont fausses.
- À surveiller : recalculer le seuil si les coûts, les données ou le modèle changent.
