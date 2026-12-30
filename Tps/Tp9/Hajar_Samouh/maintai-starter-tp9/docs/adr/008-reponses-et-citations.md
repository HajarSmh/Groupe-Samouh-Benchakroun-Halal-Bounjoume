# ADR 008 : réponses et citations de l'assistant

Date : 30/12/2026 · Auteurs : Samouh Hajar

## Contexte
L'assistant répond aux techniciens à partir des documents de l'atelier, avec un petit modèle local (`qwen2.5:1.5b`).
Une réponse fausse peut provoquer une mauvaise intervention : il faut choisir k, le seuil et le format des citations.

## Options étudiées

**Le nombre de morceaux k** (15 questions du corpus)

| k | Bon passage trouvé | « Quand a-t-on changé la courroie du compresseur C1 ? » (14 avril) |
|---|---|---|
| 1 | 10/15 | non essayé |
| 3 | 13/15 | « Je ne trouve pas » |
| 5 | 15/15 | « Le 2 mai 2025 » : faux, mais cité |

**Le seuil `SCORE_MIN`** (meilleur cosinus de chaque question)

| Questions | Meilleur cosinus | Écartées à 0,35 | Écartées à 0,45 |
|---|---|---|---|
| 15 du corpus | 0,416 à 0,734 | 0 | 2 |
| 5 hors corpus | 0,198 à 0,618 | 2 | 3 |

**Réponses jugées à la main** : sur 5, 3 justes et 2 fausses mais citées.
**Abandons** : 3 « Je ne trouve pas » sur les 5 questions hors corpus (avant le filtre des rôles).

## Décision
- **k = 3** : k = 5 trouve plus de passages, mais a donné une date fausse. Un abandon est moins dangereux.
- **`SCORE_MIN` = 0,35** : il ne perd aucune bonne question et évite d'appeler le LLM pour les questions sans rapport.
- **Citations** : le champ `sources` est obligatoire. Le code retire les documents que le modèle n'a pas reçus.
- **Rien de pertinent** : l'assistant répond « Je ne trouve pas la réponse dans les documents. »

## Conséquences
- Le technicien sait quel document ouvrir, et doit le relire avant d'agir : une source citée ne garantit pas une réponse juste.
- Le seuil ne suffit pas : certaines questions hors corpus le dépassent.
