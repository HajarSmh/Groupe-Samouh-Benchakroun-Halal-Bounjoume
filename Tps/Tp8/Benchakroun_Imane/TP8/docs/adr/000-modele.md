# ADR 000 : Taille des morceaux pour la recherche par le sens

Date : 23/12/2026 · Auteurs : Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume

## Contexte
Le chef d'atelier veut retrouver en quelques secondes le passage d'une notice ou d'une procédure
qui répond à une question, même formulée avec d'autres mots. En séance 11, le LLM lira les
morceaux trouvés pour répondre : la taille des morceaux décide à la fois de ce qu'on retrouve et
de ce que le LLM devra lire.

## Options étudiées
Mesures sur le corpus de l'atelier et les 15 questions de `rag_eval/questions.jsonl`, avec
`qwen3-embedding:0.6b` (Ollama dans Docker, sans carte graphique) :

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 77 | 0,53 | 0,80 |
| 60, 15 | 55 | 81 | 0,53 | 0,87 |
| 150, 30 | 22 | 41 | 0,67 | 0,87 |

1. **30 mots, chevauchement 10**
   - Avantages : morceaux très précis, courts à lire pour le LLM.
   - Inconvénients : le plus mauvais hit@3 (0,80) ; les morceaux perdent leur contexte (le nom de
     la machine, le titre du document) : la vidange de la presse hydraulique n'est pas retrouvée.
2. **60 mots, chevauchement 15** (valeur par défaut)
   - Avantages : bon hit@3 (0,87) ; 3 morceaux = environ 180 mots à lire en séance 11.
   - Inconvénients : hit@1 faible (0,53) : la bonne réponse n'est première qu'une fois sur deux ;
     index le plus long à construire (81 s).
3. **150 mots, chevauchement 30**
   - Avantages : le meilleur hit@1 (0,67) et le meilleur hit@3 (0,87, à égalité) ; le titre et le
     détail restent dans le même morceau ; index le plus rapide (22 vecteurs, 41 s).
   - Inconvénients : le LLM lira jusqu'à 450 mots pour 3 morceaux ; une réponse noyée dans un long
     morceau (les chiffons pleins d'huile, la courroie du compresseur C1) n'est plus retrouvée.

## Décision
Nous retenons **150 mots, chevauchement 30**. C'est la taille qui met le plus souvent le bon
passage en premier (10 questions sur 15) sans perdre de questions au top 3 par rapport à 60 mots.
Pour un technicien, le premier résultat compte le plus, et le LLM de la séance 11 répondra mieux
si le bon passage est en tête.

## Conséquences
- Facilite : moins de morceaux (22), un index rapide à reconstruire quand un document change, et
  des morceaux qui gardent leur contexte (machine, titre).
- Plus difficile : en séance 11, la consigne du LLM sera longue (jusqu'à 450 mots pour k = 3), donc
  plus lente sur nos portables ; on pourra passer à k = 1 ou 2 si le temps de réponse devient gênant.
- À surveiller : les réponses courtes noyées dans un long morceau (les 2 questions ratées à 150 mots) ;
  ajouter le titre du document à chaque morceau (exercice 5) pourrait améliorer les petites tailles.
- Mesures faites sur seulement 15 questions : une question de plus ou de moins change hit@1 de
  0,07. À refaire si le corpus ou les questions changent.
