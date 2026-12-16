# ADR 006 : Déploiement de MaintAI avec GHCR, artefact CI et Docker Compose

- **Statut :** Accepté
- **Date :** 2026-12-16
- **Contexte :** Déployer l'API FastAPI et l'interface Streamlit de MaintAI sur une machine cible ne disposant que de Docker, sans entraîner le modèle ni exécuter les tests sur la machine de déploiement.

## Décision

1. **Image applicative (`ghcr.io`) :** Le pipeline GitHub Actions (`.github/workflows/ci.yml`) exécute `ruff check`, l'entraînement, `pytest` et `docker build`, puis publie l'image `ghcr.io/<compte>/maintai:<tag>` sur `ghcr.io` uniquement lorsqu'un tag `v*` est poussé (avec `GITHUB_TOKEN` et `packages: write`). La machine de déploiement n'utilise pas `build:` dans `deploy/compose.yaml` : elle télécharge l'image désignée par `MAINTAI_IMAGE` dans `.env` via `docker compose up -d`.
2. **Modèle, données de référence et configuration :** L'image Docker ne contient ni le modèle, ni les données, ni la clé API. Les dossiers `models/` et `data/sensors.csv` proviennent de l'artefact `maintai-modele` généré par le workflow CI et sont montés en lecture seule (`:ro`) dans les conteneurs (`./logs` est monté en écriture pour `predictions.jsonl`), tandis que `MAINTAI_API_KEY` et `MAINTAI_CORS_ORIGINS` sont fournis via `.env` (exclu de Git).
3. **Retour arrière (rollback) :** En cas de problème après une mise à jour, il suffit de remettre le tag précédent dans `MAINTAI_IMAGE` (`.env`) et d'exécuter `docker compose up -d` pour revenir rapidement à la version précédente.

Dépôt de test CI/CD : [https://github.com/FiddelMyStick/MaintainAI_CI-DI](https://github.com/FiddelMyStick/MaintainAI_CI-DI) 
· Registre : ghcr.io/fiddelmystick/maintai (v0.5.0 / v0.5.1).

## Conséquences

- **Avantages :** La machine de déploiement reste légère (Docker uniquement, sans MLflow, DVC, pytest ni dépendances d'entraînement), les mises à jour et retours arrière sont rapides, et le modèle reste indépendant du code applicatif.
- **Limites :** La machine cible doit pouvoir accéder à `ghcr.io` (ou disposer de l'image en cache local), et les artefacts `models/` et `data/sensors.csv` doivent être récupérés et placés à côté de `compose.yaml` et `.env`.