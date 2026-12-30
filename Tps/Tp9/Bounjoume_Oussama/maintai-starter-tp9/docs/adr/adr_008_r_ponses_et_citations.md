# ADR 008 : réponses et citations de l'assistant

Date : 30/12/2026 · Auteurs : Bounjoume Oussama (Groupe G6)

## Contexte
L'assistant RAG de MaintAI répond aux techniciens à partir des documents de l'atelier à l'aide d'un petit modèle local. Comme une réponse inexacte peut entraîner une mauvaise intervention sur machine, il est nécessaire de fixer `k`, le seuil `SCORE_MIN`, le format obligatoire des citations et le comportement en l'absence de résultat pertinent.

## Options étudiées

**Nombre de morceaux `k` (15 questions du corpus)**

| k | Bon passage trouvé | « Quand a-t-on changé la courroie du compresseur C1 ? » (14 avril) |
|---|---|---|
| 1 | 10/15 | non testé |
| 3 | 13/15 | « Je ne trouve pas » |
| 5 | 15/15 | « Le 2 mai 2025 » (faux, mais cité) |

**Seuil `SCORE_MIN` (meilleur score cosinus par question)**

| Jeu de questions | Plage de cosinus | Écartées à 0,35 | Écartées à 0,45 |
|---|---|---|---|
| 15 questions du corpus | 0,416 à 0,734 | 0 | 2 |
| 5 questions hors corpus | 0,198 à 0,618 | 2 | 3 |

**Évaluation manuelle :** 3 réponses exactes sur 5, et 2 réponses fausses bien que citées.  
**Rejets hors corpus :** 3 réponses « Je ne trouve pas » sur 5 avant le filtrage par rôle.

## Décision
- **`k = 3`** : bien que `k = 5` remonte davantage de passages, l'ajout de contexte bruité a provoqué une date erronée mais citée. Un refus propre est préférable à une erreur affirmée.
- **`SCORE_MIN = 0,35`** : ne rejette aucune des 15 questions valides du corpus tout en évitant des appels LLM inutiles sur les requêtes les plus éloignées.
- **Citations obligatoires** : le champ `sources` est requis dans le schéma JSON (sans valeur par défaut) et filtré côté code pour ne conserver que les documents effectivement transmis au modèle.
- **Repli** : si aucun extrait ne dépasse le seuil, si le JSON est invalide ou si aucune source valide ne subsiste, l'assistant renvoie « Je ne trouve pas la réponse dans les documents. »

## Conséquences
- L'utilisateur identifie immédiatement quel document consulter et doit le vérifier avant toute intervention : la présence d'une citation ne garantit pas la fidélité sémantique de la réponse.
- Le seuil cosinus ne bloque pas toutes les questions hors corpus (certaines dépassent `0,35`), ce qui impose de conserver le filtrage par rôle et la revue humaine.