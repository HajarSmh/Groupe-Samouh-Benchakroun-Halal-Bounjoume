# ADR 007 : taille des morceaux pour la recherche dans les documents

Date : 06/12/2026 · Auteurs : solution de référence du TP8

## Contexte
L'assistant de MaintAI doit retrouver, dans 17 documents de maintenance (2367 mots), le passage qui répond
à la question d'un technicien. Les documents sont découpés en morceaux avant le calcul des vecteurs.
La séance 11 donnera au LLM les morceaux trouvés : ils doivent contenir la réponse et rester courts.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl`, modèle `qwen3-embedding:0.6b`,
portable i5 de 2019 sans carte graphique. Un « hit » : un morceau du bon document qui contient la réponse attendue.

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 | Bon document en tête |
|---|---|---|---|---|---|
| 30 mots, 10 | 118 | 168 | 8/15 | 12/15 | 12/15 |
| 60 mots, 15 | 55 | 130 | 9/15 | 13/15 | 11/15 |
| 150 mots, 30 | 22 | 103 | 10/15 | 13/15 | 12/15 |
| documents entiers | 17 | 99 | 8/15 | 14/15 | 8/15 |

1. 30 mots : des morceaux précis, mais coupés de leur contexte (le morceau « 4 000 heures : vidange » ne nomme plus la machine).
2. 60 mots : le choix par défaut du TP ; hit@3 13/15.
3. 150 mots : le meilleur hit@1 (10/15), hit@3 13/15, l'index le plus rapide des trois découpages.
4. Documents entiers : le meilleur hit@3, mais le bon document n'est en tête que 8 fois sur 15,
   et le LLM recevrait des blocs allant jusqu'à 478 mots.

## Décision
Morceaux de 150 mots, chevauchement de 30 : le meilleur hit@1 et un hit@3 égal à celui de 60 mots,
avec des morceaux encore assez courts pour que trois d'entre eux tiennent dans la consigne du LLM.

## Conséquences
- Trois morceaux de 150 mots, soit environ 450 mots ajoutés à chaque question en séance 11.
- Les deux questions ratées à hit@3 (les chiffons pleins d'huile, la courroie du compresseur C1)
  sont dans les deux documents longs : à surveiller si l'on ajoute d'autres documents de ce type.
- Mesure sur 15 questions seulement : un écart d'une question vaut 7 points ; refaire la mesure quand le jeu de test grandit.
