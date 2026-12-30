# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** …  ·  **Membres :** …  ·  **Date :** …

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
(collez ici)
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

…

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
(collez ici)
```

Sortie de `python -m maintai.evaluation` :

```
(collez ici)
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | … | … |
| rappel / précision | … | … | … |
| coût pour 1 000 relevés (DH) | … | … | … |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

…

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
(collez ici)
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

…

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
(collez ici)
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
(collez ici)
```

…

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
(collez ici)
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | … |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | … |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | … |
| client et interface (le client Python, l'application Streamlit) | … |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | … |
| livraison (paquet, Docker, CI, fiche du modèle) | … |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui / non.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

…

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

…

## 8. Ce qui reste flou

…
