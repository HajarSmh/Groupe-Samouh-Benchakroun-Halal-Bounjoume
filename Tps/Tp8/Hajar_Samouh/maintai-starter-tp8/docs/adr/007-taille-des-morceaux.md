# ADR 007 : taille des morceaux

Date : 23/12/2026 · Auteur : Samouh Hajar                                  

## Contexte
La recherche doit retrouver le bon passage des documents de maintenance. En séance 11, le LLM lira les morceaux trouvés, sur nos PC : leur taille joue sur la qualité et sur la quantité de texte à lire.

## Options étudiées
Mesures sur 15 questions.

1. 30 mots, chevauchement 10 : peu de texte à lire, mais hit@1 = 0,53 et hit@3 = 0,73 (118 morceaux, 59 s).
2. 60 mots, chevauchement 15 : hit@3 = 0,87 avec des morceaux courts, mais hit@1 = 0,53 (55 morceaux, 53 s).
3. 150 mots, chevauchement 30 : meilleurs hit@1 = 0,67 et hit@3 = 0,87, mais beaucoup plus de texte à lire (22 morceaux, 43 s).

## Décision
Nous retenons 60 mots avec un chevauchement de 15. Son hit@3 égale celui de 150 mots, et trois morceaux font au plus 180 mots au lieu de 450 à lire pour le LLM.

## Conséquences
La consigne de la séance 11 sera plus courte, ce qui devrait réduire le temps de réponse (non mesuré). Il faudra donner au LLM les 3 premiers morceaux, car le premier seul est moins fiable (hit@1 = 0,53 contre 0,67 en 150 mots). Les questions sur le moteur brûlant et la vidange de la presse restent ratées. Avec 15 questions, les écarts sont fragiles : à revérifier avec un jeu de test plus grand.