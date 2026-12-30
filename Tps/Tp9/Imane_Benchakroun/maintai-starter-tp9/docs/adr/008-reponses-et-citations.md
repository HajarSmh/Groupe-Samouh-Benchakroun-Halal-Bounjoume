# ADR 008 : Réponses et citations de l'assistant

Date : 30/12/2026 · Auteurs : Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume

## Contexte
L'assistant répond aux questions des techniciens à partir des documents de l'atelier, avec un petit
modèle local (qwen2.5:1.5b) qui peut inventer ou mélanger des passages. Il faut décider combien de
morceaux lui donner (k), à partir de quel cosinus un morceau est assez proche (`SCORE_MIN`), comment
il cite ses sources, et ce qu'il répond quand rien de pertinent n'est trouvé.

## Options étudiées
Mesures sur mon index (23 morceaux de 150 mots, chevauchement 30, qwen3-embedding:0.6b).

Meilleur cosinus des 5 questions hors corpus (`rag_eval/hors_corpus.jsonl`) :

| Question | Meilleur cosinus | Document le plus proche |
|---|---|---|
| Couple de serrage des boulons du moteur de la presse 3 | 0,616 | rapport_incident_2024_03.md |
| Durée de vie d'une batterie de chariot élévateur | 0,490 | manuel_atelier.md |
| Prix d'un roulement 6205 chez notre fournisseur | 0,394 | procedure_lubrification.md |
| Directeur de l'usine | 0,341 | manuel_atelier.md |
| Capitale du Maroc | 0,199 | rapport_incident_2025_01.md |

Cinq réponses jugées à la main : 3 justes (vibration, vidange, capitale : « Je ne trouve pas »),
1 fausse mais citée (moteur brûlant : la procédure dit d'arrêter au-delà de 85 °C, le modèle a répondu
« Non, pas en dessous de 70 °C »), 1 fuite du prix du contrat avant le filtre des rôles (corrigée au
sprint 3).

1. **Pas de seuil** : tout part au LLM.
   - Avantage : aucune bonne question perdue.
   - Inconvénient : même « Quelle est la capitale du Maroc ? » appelle le LLM (20 s environ) et le
     laisse improviser à partir de passages sans rapport.
2. **`SCORE_MIN` = 0,35** (le seuil du starter).
   - Avantage : coupe les questions sans rapport avant le LLM (capitale 0,199 et directeur 0,341 :
     « Je ne trouve pas » en 1,5 s) ; reste sous la plus faible bonne question mesurée par le
     polycopié (0,415).
   - Inconvénient : 3 questions hors corpus sur 5 passent quand même le seuil (0,394 à 0,616) ; c'est
     ensuite la règle 2 de la consigne qui doit faire dire « Je ne trouve pas » au modèle.
3. **`SCORE_MIN` = 0,45**.
   - Avantage : écarterait aussi la question du prix (0,394).
   - Inconvénient : le polycopié mesure 2 bonnes questions perdues à 0,45 ; et le couple de serrage
     (0,616) et la batterie (0,490) passeraient encore : les deux familles se chevauchent, aucun seuil
     ne les sépare.
4. **k = 1 ou k = 3** morceaux donnés au LLM.
   - k = 1 : consigne courte, mais le bon passage n'est premier que 10 fois sur 15 (hit@1 = 0,67,
     ADR 007).
   - k = 3 : hit@3 = 0,87, au prix d'une consigne plus longue (jusqu'à 450 mots) et d'une réponse
     de 20 à 55 s.

## Décision
- **k = 3** : la bonne réponse est plus souvent parmi 3 morceaux que dans le premier seul.
- **`SCORE_MIN` = 0,35** : il écarte les questions sans rapport, sans perdre de bonnes questions.
  Aucun seuil ne sépare toutes les questions hors corpus des bonnes ; le seuil n'est qu'une première
  couche, la règle 2 de la consigne fait le reste.
- **Citations** : le champ `sources` (liste des noms de fichiers) est **obligatoire** dans le schéma
  JSON imposé au modèle ; le code garde seulement les sources qui font partie des morceaux réellement
  donnés, sans doublon. Une réponse sans aucune source vérifiable n'est pas rendue.
- **Rien de pertinent** : si aucun morceau n'atteint 0,35, ou si la réponse du modèle n'est pas un
  JSON valide, ou si aucune de ses sources n'est vérifiable, l'assistant répond exactement
  « Je ne trouve pas la réponse dans les documents. », sans source, et sans appeler le LLM dans le
  premier cas.

## Conséquences
- Une question sans rapport reçoit « Je ne trouve pas » en 1,5 s au lieu de 20 s, sans charger le LLM.
- Toute réponse rendue cite au moins un document réellement lu : le technicien peut vérifier.
- Une citation ne prouve pas que la réponse est juste (le cas du moteur brûlant) : l'assistant reste
  une aide à la lecture des documents, MaintAI n'agit jamais à partir de sa réponse.
- À surveiller : les questions hors corpus proches du corpus (couple de serrage, 0,616), qui passent le
  seuil ; et le seuil à revoir si le modèle d'embedding ou le corpus change.
