# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G6  ·  **Membres :** Oussama Bounjoume  ·  **Date :** 30/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```text
(à coller après l'exécution du starter TP10 dans TP/TP10)
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas que 0,3 : le ratio coût d'une fausse alerte / coût d'une panne ratée est faible (1 500 / 10 000 = 0,15), donc il vaut mieux déclencher plus d'alertes pour éviter des pannes coûteuses.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
# À coller depuis maintai/evaluation.py une fois implémenté
```

Sortie de `python -m maintai.evaluation` :

```text
(à coller après exécution avec --cout-panne 10000 --cout-alerte 1500)
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | à mesurer | à mesurer |
| rappel / précision | à mesurer | à mesurer | à mesurer |
| coût pour 1 000 relevés (DH) | à mesurer | à mesurer | à mesurer |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 pondère symétriquement précision et rappel, alors que le coût métier est asymétrique (10 000 DH vs 1 500 DH).

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```text
(à coller après exécution)
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

À vérifier sur la sortie réelle : la permutation mesure l'impact sur la métrique choisie (sensible aux corrélations et au seuil), contrairement aux coefficients linéaires bruts.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
# À coller depuis maintai/explain.py et maintai/api/main.py
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```json
{"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}
```

L'alerte est portée principalement par la vibration et la température ; une inspection ciblée est recommandée avant arrêt complet.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
# À coller depuis tests/test_comportement.py
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `tests/test_data.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `tests/test_train.py`, `tests/test_tracking.py`, `tests/test_comportement.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `tests/test_api.py`, `tests/test_security.py`, `tests/test_monitoring.py` |
| client et interface (le client Python, l'application Streamlit) | `tests/test_client.py`, `tests/test_ui.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `tests/test_llm.py`, `tests/test_rag.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `tests/test_package.py`, `tests/test_docker.py`, `tests/test_ci.py`, `tests/test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : à vérifier après exécution.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

À renseigner après publication de la branche/tag `v1.0.0` sur le dépôt GitHub.

## 5. Décision : l'ADR 009 « le seuil par le coût »

Rédigé dans `docs/adr/009-seuil-par-le-cout.md` à partir de `docs/adr/000-modele.md` (coûts 10 000 DH / 1 500 DH, seuil retenu, impact sur les alertes et pannes ratées).

## 6. Questions de compréhension

1. **Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**  
   Non : l'exactitude globale est masquée par le déséquilibre de classes ; le modèle reste utile s'il détecte mieux les pannes (rappel/coût).
2. **Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**  
   Un seuil arbitraire à 0,50 ignore le déséquilibre et le ratio de coûts (10 000 DH vs 1 500 DH) ; il faut comparer son coût total au seuil optimisé.
3. **Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**  
   Une forêt aléatoire moyenne des arbres non linéaires ; il n'y a pas de décomposition additive exacte dans l'espace logit sans méthode dédiée (ex. TreeSHAP).
4. **Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**  
   Le contrat technique est intact, mais la fonction métier/décision a changé (dérive des données, nouveau seuil, inversion de sens ou régression de rappel).

## 7. Le rendu Git

Branche `tp10` / PR / CI / tag `v1.0.0` (à compléter après push).

## 8. Ce qui reste flou

Calibration du seuil sur données réelles (vs synthétiques) et validation des cas limites hors distribution.