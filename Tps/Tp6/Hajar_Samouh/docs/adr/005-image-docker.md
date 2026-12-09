# ADR 005 : ce que contient l'image Docker de MaintAI

**Statut :** accepté
**Date :** 09/12/2026

## Contexte

MaintAI doit tourner sur un serveur où personne ne prépare de `.venv`. Nous emballons l'API et l'interface dans une image `maintai:0.4.0`, lancée dans des conteneurs (`docker run`, puis Docker Compose). Il faut décider ce qui entre dans l'image, ce qui arrive au lancement, et ce que `.dockerignore` laisse dehors.

## Décision 1 : le modèle arrive par un volume, il n'est pas dans l'image

L'image contient Linux, Python 3.11, les bibliothèques aux versions figées (`requirements-docker.txt`) et le code (`maintai/`, `ui/`). Le modèle (`models/`) est monté au lancement en lecture seule : `-v "<dossier>\models:/app/models:ro"` avec `docker run`, ou `./models:/app/models:ro` dans `compose.yaml`. Les données (`data/`) sont montées de la même façon, et la clé API arrive par `--env-file .env`.

| | Modèle par un volume (choisi) | Modèle dans l'image (écarté) |
|---|---|---|
| On gagne | un nouveau modèle sans reconstruire l'image ; une image plus légère ; une même image pour tous les modèles ; code et modèle qui évoluent séparément | une image autonome : un seul objet à livrer, rien à monter, pas de risque d'oublier le volume |
| On perd | l'autonomie : sans `-v`, l'API démarre mais répond `model_loaded:false` et 503 ; il faut penser au volume à chaque lancement | un rebuild à chaque réentraînement ; une image plus lourde ; le modèle (donné issu des données) mélangé au code et partagé avec l'image |

Nous l'avons observé : sans volume, `/health` répond 200 avec `model_loaded:false` et `/v1/predict` répond 503.

## Décision 2 : ce que `.dockerignore` laisse dehors

`.dockerignore` exclut `.venv/`, `data/`, `models/`, `.env`, `mlflow.db`, `mlruns/`, `.dvc/`, `tests/`, `.git/` et les caches (`__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `dist/`).

| Exclu | Pourquoi |
|---|---|
| `.env` | il contient la clé API : un secret ne doit jamais entrer dans une image qu'on peut partager |
| `models/`, `data/` | ils changent sans nouveau code et arrivent par volumes (décision 1) |
| `.venv/` | l'environnement du PC (Windows) ne sert à rien dans une image Linux et pèse très lourd |
| `mlflow.db`, `mlruns/`, `.dvc/` | outils d'entraînement et de versionnement, absents de l'image (ni `mlflow`, ni `dvc`) |
| `tests/` | on ne teste pas dans l'image |
| `.git/` et caches | inutiles à l'exécution, ils alourdissent le contexte de build |

| | Exclure (choisi) | Tout copier (écarté) |
|---|---|---|
| On gagne | pas de secret ni de données dans l'image ; un contexte de build petit et donc un build plus rapide ; une image reproductible | aucun fichier à lister ; tout est présent dans l'image, y compris le modèle |
| On perd | les fichiers exclus doivent être fournis autrement (volumes, `--env-file`) ; une liste à tenir à jour | un risque de fuite de la clé et des données ; une image lourde, rebuild à chaque changement de fichier inutile, résultat différent d'un PC à l'autre |

## Décision 3 : versions figées dans `requirements-docker.txt`

Les bibliothèques sont fixées (`scikit-learn==1.8.0`, etc.). Le modèle `joblib` doit être chargé par la version de scikit-learn qui l'a produit.

| | Versions figées (choisi) | Versions libres `>=` (écarté) |
|---|---|---|
| On gagne | une image reproductible, un modèle chargé comme prévu | les mises à jour de sécurité et de corrections sans intervention |
| On perd | les mises à jour à faire à la main | un build qui peut changer d'un mois à l'autre, avec des résultats du modèle potentiellement faux |

## Conséquences

- Le lancement demande le volume du modèle, `--env-file .env` ou `docker compose up`.
- L'image ne va pas dans Git : elle se reconstruit à partir du `Dockerfile`.
- Le modèle doit être entraîné avec les mêmes versions de bibliothèques que l'image, sinon scikit-learn émet un `InconsistentVersionWarning` (observé : modèle entraîné en 1.9.1, image en 1.8.0).