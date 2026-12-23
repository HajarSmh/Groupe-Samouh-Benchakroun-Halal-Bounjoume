# ADR 007 : Taille des morceaux pour l'index RAG

Date : 23/12/2026 · Auteurs : Oussama Bounjoume

## Contexte

L'index RAG découpe les 17 documents de `corpus/` en morceaux vectorisés par `Qwen3-Embedding-0.6B-Q8_0.gguf` (via `llama-server.exe` sur Elucidator) pour répondre aux questions de `rag_eval/questions.jsonl`. Il faut choisir un compromis entre précision de récupération (`hit@1`, `hit@3`), coût d'indexation et taille du contexte envoyé au LLM.

## Options étudiées

1. **30 mots / chevauchement 10** : 118 morceaux, indexation 0.46 s, `hit@1 = 0.53`, `hit@3 = 0.80` (3 ratées @3).
2. **60 mots / chevauchement 15 (référence)** : 55 morceaux, indexation 0.52 s, `hit@1 = 0.53`, `hit@3 = 0.87` (2 ratées @3).
3. **150 mots / chevauchement 30** : 22 morceaux, indexation 0.18 s, `hit@1 = 0.67`, `hit@3 = 0.87` (2 ratées @3).

## Décision

Retenir **150 mots avec chevauchement de 30**, car il obtient le meilleur `hit@1` (0.67), égalise le meilleur `hit@3` (0.87) et réduit l'indexation à 22 morceaux (0.18 s).

## Conséquences

- **Facilite** : récupération plus fiable au premier rang et index plus léger.
- **Rend plus difficile** : davantage de texte par morceau à injecter au LLM lors de la séance 11.
- **À surveiller** : les questions courtes ratées en `@3` (ex. `manuel_atelier.md`, `registre_maintenance_2025.md`).
