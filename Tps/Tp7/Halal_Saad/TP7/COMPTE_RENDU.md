# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** …  ·  **Membres :** …  ·  **Date :** …

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

- .github\workflows\ci.yml

Dernière ligne de `python -m pytest` après la mise en place :

```
================================================================== 8 failed, 42 passed, 4 warnings in 49.48s ===================================================================
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
(collez ici)
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | |
| durée | |
| étape en échec | |
| étapes et job « skipped » | |
| tests en échec (journal de l'étape rouge) | |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

…

Pourquoi ne faut-il pas fusionner une pull request rouge ?

…

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
(collez ici)
```

Réponse de `GET /stats` après vos essais :

```
(collez ici)
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | | |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | | |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

…

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/…/maintai:…
```

Sur le PC de déploiement (prénom du membre : …), sortie de `docker compose ps` :

```
(collez ici)
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` | |
| l'interface Streamlit | `http://<IP>:8501` | |
| `simulate --url ... --hotter 15` | | |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
(collez ici)
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

…

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | | | |
| version 2 | | | |
| retour arrière | | | |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

…

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | | | |
| Ce qu'il faut installer ou payer | | | |
| Suivi des expériences | | | |
| Pipeline d'entraînement planifié | | | |
| Mise en service du modèle | | | |
| Surveillance | | | |
| Quand ça vaut la complexité | | | |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

…

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

…

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   …
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   …
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   …
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   …

## 8. Le rendu Git

- Lien de la pull request : …
- La CI est verte sur la pull request : oui / non
- Le tag `tp7` existe sur GitHub : oui / non
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? oui / non

## 9. Ce qui reste flou

…
