# ADR 008 : réponses et citations de l'assistant

**Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 30/12/2026 12h20

## Contexte
L'assistant de MaintAI répond aux techniciens à partir de 18 documents (23 morceaux de 150 mots, ADR 007), avec un petit
modèle local (`qwen2.5:1.5b`) sur un portable sans carte graphique. Une réponse inventée peut conduire à une mauvaise
intervention : il faut décider ce que le modèle lit, comment il cite, et ce qu'il fait quand il ne sait pas.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl` et les 5 de `rag_eval/hors_corpus.jsonl`, rôle technicien,
réponses jugées en relisant le document.

| Questions | Justes | Fausses mais citées | Abandons |
|---|---|---|---|
| 15 du corpus | 10 | 3 (moteur brûlant, bruit du compresseur, chiffons) | 2 (pression d'air, courroie de C1) |
| 5 hors corpus | 4 (« Je ne trouve pas ») | 1 (durée de vie d'une batterie) | sans objet |

1. **Nombre de morceaux.** Avec k = 1, le bon passage est trouvé pour 10 questions sur 15 ; avec k = 3, pour 13. Chaque morceau ajouté allonge la consigne, et une réponse prend déjà 10 à 40 s (64 s pour la première).
2. **Seuil.** Le meilleur cosinus va de 0,415 à 0,733 pour les questions du corpus. Hors corpus : 0,198 (capitale du Maroc), 0,341 (directeur), 0,394 (prix du roulement), 0,488 (batterie), 0,616 (couple de serrage). Les deux familles se chevauchent : aucun seuil ne les sépare.
   - 0,35 : garde les 15 questions du corpus, écarte 2 questions hors corpus sans appeler le LLM (environ 3 s).
   - 0,45 : écarte une question hors corpus de plus, mais perd 2 questions du corpus (0,415 et 0,434).
3. **Citations.** Texte libre dans la réponse : impossible à vérifier simplement. Liste facultative : le modèle peut ne pas la remplir. Liste obligatoire dans le schéma JSON : vérifiable par le code.

## Décision
- **k = 3** et **SCORE_MIN = 0,35**. Le seuil n'écarte que les questions sans rapport ; la règle 2 de la consigne fait le reste.
- **Citations** : un champ obligatoire `sources: list[str]` avec les noms des documents. Le code retire les doublons et les sources que le modèle n'a pas reçues.
- **Rien de pertinent** : l'assistant rend exactement « Je ne trouve pas la réponse dans les documents. », sans source, dans quatre cas : aucun morceau n'atteint le seuil, le JSON est invalide, aucune source n'est valable, ou le modèle le dit. Pour un technicien, un abandon vaut mieux qu'une réponse inventée.

## Conséquences
- Une source citée prouve que le document a été lu, pas que la réponse est vraie : 3 réponses sur 15 sont fausses et citées. La plus grave dit de ne pas arrêter un moteur brûlant, alors que la procédure impose l'arrêt au-delà de 85 °C. L'interface affiche les sources pour que le technicien vérifie, et MaintAI n'agit jamais à partir d'une réponse.
- Le document cité n'est pas toujours le bon : la recharge du chariot est juste, mais citée depuis `organisation_maintenance.md` au lieu de `manuel_atelier.md`.
- Deux erreurs viennent de la recherche : le passage sur les chiffons et celui sur la courroie de C1 ne sont pas parmi les 3 morceaux. Changer le seuil n'y ferait rien ; il faudrait découper par sections (à revoir avec l'ADR 007).
- À surveiller : refaire ces mesures si le modèle, le corpus ou la taille des morceaux change. Avec 15 questions, un écart d'une question vaut 7 points.
