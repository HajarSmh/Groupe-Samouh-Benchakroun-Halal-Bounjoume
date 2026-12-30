# ADR 008 : réponses de l'assistant et citations

Date : 11/12/2026 · Auteurs : solution de référence du TP9

## Contexte
L'assistant répond aux techniciens à partir de 18 documents (dont un réservé à l'administrateur), découpés
en morceaux de 150 mots (ADR 007). Le LLM est `qwen2.5:1.5b` sur un portable sans carte graphique.
Il faut décider ce que le LLM reçoit, comment il cite, et ce qu'il dit quand les documents ne répondent pas.

## Mesures
15 questions de `rag_eval/questions.jsonl` et 5 de `rag_eval/hors_corpus.jsonl`, k = 3, réponses jugées à la main.

| | Résultat |
|---|---|
| Réponses justes et fidèles | 10/15 |
| Réponses fausses (mélange de deux documents, ou d'une phrase voisine) | 3/15 (brûlant, bruit métallique, chiffons) |
| « Je ne trouve pas » alors que la réponse existe | 2/15 (pression des prises d'air, courroie du C1) |
| Contrôle automatique « mots attendus dans la réponse » | 8/15 : il sous-estime, une bonne réponse peut reformuler |
| Questions hors corpus : « Je ne trouve pas » | 4/5 ; la cinquième (durée de vie d'une batterie) reçoit la durée de charge |
| Meilleur cosinus, questions du corpus | 0,415 à 0,733 |
| Meilleur cosinus, questions hors corpus | 0,198 à 0,616 |
| Temps d'une réponse | 6 s sans appel au LLM, 13 à 45 s avec |

## Décision
1. k = 3, et seuil `SCORE_MIN = 0,35` : les deux plages de cosinus se chevauchent, aucun seuil ne sépare
   les deux familles de questions. 0,35 n'écarte que les questions sans rapport (6 s au lieu de 20 à 40 s) ;
   à 0,45, deux bonnes questions étaient perdues.
2. Sortie imposée `{"reponse": ..., "sources": [...]}`, avec `sources` **obligatoire** dans le schéma :
   avec une valeur par défaut, le modèle ne remplissait jamais le champ.
3. Une source n'est gardée que si elle fait partie des morceaux donnés ; une réponse sans source gardée
   devient « Je ne trouve pas la réponse dans les documents. »
4. Quand rien n'est trouvé : cette phrase exacte, sans source, et l'interface la montre comme telle.

## Conséquences
- Une source vérifiée n'est pas une réponse vérifiée : deux réponses fausses citaient un vrai document.
  L'interface montre toujours les sources, pour que le technicien puisse relire.
- 3 réponses fausses sur 15 : l'assistant aide à trouver la procédure, il ne remplace pas sa lecture.
- La mesure de fidélité est faite à la main ; elle est à refaire quand le corpus ou le modèle change.
