# ADR 009 : Le seuil d'alerte choisi par le coût

Date : 30/12/2026 · Auteurs : Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Une panne ratée coûte environ 10 000 DH
(arrêt de production, réparation), une fausse alerte environ 1 500 DH (une inspection inutile). Le
seuil 0,3 de l'ADR 004 avait été choisi à l'œil ; il faut le choisir d'après ce que coûtent les erreurs.

## Options étudiées
Mesures sur le jeu de test (1 000 relevés, dont 136 pannes), sortie de `python -m maintai.evaluation` :

| Seuil | Pannes vues (VP) | Fausses alertes (FP) | Pannes ratées (FN) | Rappel | Précision | F1 | Coût (DH) |
|---|---|---|---|---|---|---|---|
| 0,15 | 119 | 119 | 17 | 0,875 | 0,500 | 0,636 | 348 500 |
| 0,30 | 102 | 62 | 34 | 0,750 | 0,622 | 0,680 | 433 000 |
| 0,35 | 98 | 53 | 38 | 0,721 | 0,649 | 0,683 | 459 500 |
| 0,50 | 78 | 28 | 58 | 0,574 | 0,736 | 0,645 | 622 000 |

1. **Garder 0,3** (ADR 004)
   - Avantage : moins d'alertes (164 pour 1 000 relevés), précision 0,622.
   - Inconvénient : 34 pannes ratées sur 136 ; coût 433 000 DH, 84 500 DH de plus que le moins cher.
2. **Le seuil du meilleur F1 (0,35)**
   - Avantage : le meilleur équilibre rappel / précision (F1 0,683).
   - Inconvénient : le F1 compte une panne ratée et une fausse alerte comme si elles coûtaient
     pareil ; ici une panne ratée coûte presque 7 fois plus. Coût 459 500 DH, 38 pannes ratées.
3. **Le seuil le moins cher (0,15)**
   - Avantage : le coût le plus bas (348 500 DH) ; 119 pannes vues sur 136 (rappel 0,875).
   - Inconvénient : 238 alertes pour 1 000 relevés, dont la moitié sont fausses (précision 0,500).

Le seuil théorique, si les probabilités du modèle étaient parfaitement calibrées, vaut
1 500 / (1 500 + 10 000) = 0,130 : le seuil mesuré (0,15) en est proche.

## Décision
Nous retenons **0,15**, mis par défaut dans `maintai/config.py` (`MAINTAI_THRESHOLD`). C'est le seuil
le moins cher pour l'atelier : une panne ratée coûte bien plus qu'une inspection inutile, donc il vaut
mieux alerter plus tôt.

## Conséquences
- Pour 1 000 relevés : 238 alertes au lieu de 164 avec 0,3, mais 17 pannes ratées au lieu de 34 ;
  84 500 DH économisés.
- Les techniciens feront plus d'inspections : une alerte sur deux ne trouvera rien. Il faut le leur
  dire, pour qu'ils ne cessent pas de croire aux alertes.
- Le test `test_qualite_minimale_au_seuil_choisi` garde ce niveau dans la CI (rappel ≥ 0,85,
  précision ≥ 0,45).
- À revoir si les coûts changent (le seuil dépend du rapport des deux coûts) ou si le modèle est
  réentraîné sur des données réelles.
