# ADR 009 : le seuil d'alerte choisi par le coût

**Groupe :** G6  ·  **Membres :** Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama  ·  **Date :** 30/12/2026 18h02

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Le seuil de 0,30, choisi à l'œil au TP7 (ADR 004),
laisse passer une panne sur quatre. Les deux erreurs n'ont pas le même prix :

- une panne ratée (faux négatif) : 10 000 DH ;
- une fausse alerte (faux positif) : 1 500 DH.

Ces deux montants sont ceux de l'énoncé du TP10, pas des factures de l'atelier.

## Mesures
`python -m maintai.evaluation`, sur les 1 000 relevés du jeu de test, dont 136 pannes.

| Seuil | Alertes | Pannes ratées | Fausses alertes | Rappel | Précision | F1 | Coût (DH) |
|---|---|---|---|---|---|---|---|
| **0,15** | 238 | 17 | 119 | 0,875 | 0,500 | 0,636 | **348 500** |
| 0,30 | 164 | 34 | 62 | 0,750 | 0,622 | 0,680 | 433 000 |
| 0,35 | 151 | 38 | 53 | 0,721 | 0,649 | **0,683** | 459 500 |
| 0,50 | 106 | 58 | 28 | 0,574 | 0,736 | 0,645 | 622 000 |

Seuil théorique, si les probabilités sont justes : 1 500 / (1 500 + 10 000) = 0,130.

## Options étudiées
1. Garder 0,30 : rien à changer, moins d'alertes ; mais 34 pannes ratées et 84 500 DH de plus que l'option 3.
2. Le meilleur F1 (0,35) : le meilleur équilibre entre rappel et précision ; mais le F1 ignore les prix, et ce
   seuil coûte 111 000 DH de plus que l'option 3.
3. Le moins cher (0,15) : 17 pannes ratées seulement ; mais une alerte sur deux est fausse.

## Décision
Seuil par défaut : **0,15** (`MAINTAI_THRESHOLD` dans `maintai/config.py`). C'est le moins cher des 19 seuils
mesurés, et il est proche du seuil théorique (0,130), ce qui confirme que la mesure est cohérente.

## Conséquences
- Pour 1 000 relevés, l'atelier reçoit 238 alertes au lieu de 164 (74 de plus) et rate 17 pannes au lieu de 34.
- Une alerte sur deux est fausse : une alerte demande une vérification, pas un arrêt automatique. Si l'équipe
  cesse de croire aux alertes, le gain disparaît ; il faudra suivre la part d'alertes ignorées.
- Le test `test_qualite_minimale_au_seuil_choisi` bloque la CI si le rappel passe sous 0,85 ou la précision sous 0,45.
- Le seuil a été choisi sur le jeu de test : le coût annoncé est un peu optimiste. Autour du minimum la courbe est
  plate (354 500 DH à 0,10 ; 364 000 DH à 0,20) : le choix exact entre ces valeurs est peu critique.
- À recalculer si les coûts changent (`--cout-panne`, `--cout-alerte`), si les données changent ou après un
  changement de modèle.
