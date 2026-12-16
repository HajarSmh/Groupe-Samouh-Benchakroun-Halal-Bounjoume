# Compte rendu · TP7 : intégration continue, surveillance et déploiement

***Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 16/12/2026 22h07

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt. Le code du projet est dans `TP/TP7`.

Dernière ligne de `python -m pytest` après la mise en place :

```
======================== 8 failed, 42 passed, 6 warnings in 8.59s ========================
```

Dépôt de test CI/CD et GHCR : https://github.com/saadhalal701/MaintainAI_CI-DI

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/saadhalal701/MaintainAI_CI-DI/actions |
| durée | Environ 2 min 50 s. Run du tag `v0.5.1` : 3 min 4 s (`test` 1 min 42 s, `image` 1 min 14 s) |
| étape en échec | `docker push` : publication refusée par GHCR (`denied`) avant la correction des permissions |
| étapes et job « skipped » | La publication est ignorée sans tag `v*` ; le job `image` est ignoré si `test` échoue |
| tests en échec (journal de l'étape rouge) | En local, avant les sprints : `test_workflow_lints_tests_and_builds_the_image`, `test_image_is_built_only_after_green_tests`, `test_image_is_published_only_for_version_tags_without_a_written_password` et les 5 tests de `tests/test_monitoring.py` |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Aucun workflow n'est lancé : GitHub Actions cherche les workflows uniquement dans `.github/workflows/` à la racine du dépôt.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une vérification a échoué (style, tests ou construction de l'image). La fusion ferait entrer du code défectueux dans `main`.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-12-16 17:00:02,469 INFO POST /v1/predict 200 2.2 ms
api-1  | 2026-12-16 17:00:02,472 INFO POST /v1/predict 200 1.8 ms
api-1  | 2026-12-16 17:00:14,113 INFO GET /stats 200 0.7 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":100,"errors":0,"mean_latency_ms":1.8,"by_status":{"200":100}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `python -m maintai.simulate --key "$MAINTAI_API_KEY"` | `temperature_c` 0.02, `vibration_mm_s` 0.06, `load_pct` 0.02, `runtime_hours` 0.12 : pas de dérive | `0` |
| puis plus chauds | `python -m maintai.simulate --key "$MAINTAI_API_KEY" --hotter 15 --seed 2` | `temperature_c` 0.76 (`DÉRIVE`), `vibration_mm_s` 0.03, `load_pct` 0.04, `runtime_hours` 0.13 : dérive sur `temperature_c` | `1` |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

https://github.com/saadhalal701/MaintainAI_CI-DI/actions, environ 3 minutes, vert (`test` et `image` réussis).

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/saadhalal701/maintai:v0.5.0
```

Sur le PC de déploiement , sortie de `docker compose ps` :

```
NAME                 IMAGE                                  COMMAND                  SERVICE   CREATED         STATUS         PORTS
maintai-prod-api-1   ghcr.io/saadhalal701/maintai:v0.5.0   "uvicorn maintai.api…"   api       6 seconds ago   Up 5 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/saadhalal701/maintai:v0.5.0   "python -m streamlit…"   ui        6 seconds ago   Up 5 seconds   8000/tcp, 0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` (vérifié sur `http://localhost:8000/health`) | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://<IP>:8501` (port `8501` exposé sur `maintai-prod-ui-1`) | L'interface est accessible sur le port `8501`. |
| `simulate --url ... --hotter 15` | `http://localhost:8000` (`--hotter 15`) | `50 relevés envoyés à http://localhost:8000 : 16 alertes` |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
exit=1
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Le journal du PC de déploiement ne contient que les relevés chauds. Au sprint 2, ils étaient mélangés à 50 relevés normaux, ce qui rapprochait la moyenne de celle de l'entraînement.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/saadhalal701/maintai:v0.5.0` | `0.5.0` | 35,6 s (téléchargement + démarrage) |
| version 2 | `ghcr.io/saadhalal701/maintai:v0.5.1` | `0.5.0` (`__version__` non modifié) | 27,6 s (téléchargement + démarrage) |
| retour arrière | `ghcr.io/saadhalal701/maintai:v0.5.0` | `0.5.0` | 1,3 s (image déjà en local) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker avec Compose, `compose.yaml`, un fichier `.env` (`MAINTAI_IMAGE`, `MAINTAI_API_KEY`, `MAINTAI_CORS_ORIGINS`), le dossier `models/` et `data/sensors.csv`. Il n'y a ni code source, ni Python à installer, ni outils d'entraînement ou de test.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Nos PC, runners GitHub, registre GHCR | Cluster Kubernetes | Cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | Outils gratuits, compte GitHub (gratuit dans certaines limites) | Un cluster et Kubeflow à installer et maintenir | Abonnement Azure, payé à l'usage |
| Suivi des expériences | MLflow | ML Metadata, Katib, TensorBoard | Azure ML Studio |
| Pipeline d'entraînement planifié | GitHub Actions avec `on: schedule` | Kubeflow Pipelines | Azure ML Pipelines |
| Mise en service du modèle | Image Docker, FastAPI, Streamlit | KServe | Endpoints Azure ML |
| Surveillance | Journaux, `/stats`, `maintai.drift` | Prometheus et Grafana | Model Monitor, Application Insights |
| Quand ça vaut la complexité | Petit ou moyen projet, petite équipe | Plusieurs équipes déjà sur Kubernetes | Entreprise déjà sur Azure |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Garder la chaîne actuelle : elle est simple, peu coûteuse et suffisante pour un petit modèle tabulaire. Nous changerions d'avis avec de nombreux modèles, des entraînements lourds et fréquents ou des exigences fortes de gouvernance et de sécurité.

## 6. Décision : l'ADR 006

L'image est publiée sur `ghcr.io` pour les tags `v*` puis téléchargée sur le PC de déploiement, tandis que le modèle et les données viennent de l'artefact `maintai-modele`, montés en volumes. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` (fichier `.env`) puis on lance `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie le style, l'entraînement, les tests et la construction de l'image. Elle ne vérifie pas les données réelles, la dérive, la tenue en charge ni la configuration du PC de déploiement.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Pour ne publier que des versions choisies et identifiables, sans remplir le registre d'images intermédiaires.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   C'est le jeton temporaire `GITHUB_TOKEN`, créé automatiquement par GitHub Actions et autorisé à publier grâce à `packages: write`.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le 3e niveau, la surveillance des données avec `maintai.drift`. Il signale un changement des données reçues, sans prouver à lui seul que les prédictions sont fausses.

## 8. Le rendu Git

- Lien de la pull request :
- La CI est verte sur la pull request : 
- Le tag `tp7` existe sur GitHub :
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ?

## 9. Ce qui reste flou

L'organisation du rendu entre le dépôt de test et le dépôt du cours, et l'accès à l'application depuis une autre machine du réseau (ports, pare-feu).