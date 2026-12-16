# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Author :** Hajar Samouh  · **Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 2026-12-16 **Heure :** 20:46

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

Il est dans `.github/workflows/ci.yml`, à la racine du dépôt. Le projet, lui, est dans `TP/TP7`.

Dernière ligne de `python -m pytest` après la mise en place :

```
======================== 8 failed, 42 passed, 6 warnings in 6.39s ===============================
```

Dépôt de test CI/CD et GHCR : [https://github.com/HajarSmh/MaintainAI_CI-DI](https://github.com/HajarSmh/MaintainAI_CI-DI)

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
    working-directory: TP/TP7          # le projet est dans ce dossier du dépôt

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      - run: pip install -r requirements.txt   # 3. les bibliothèques
      - run: pip install -e .                  #    puis le package
      - run: ruff check maintai tests ui       # 4. le style
      - run: python -m maintai.dataset         # 5. les données
      - run: python -m maintai.train           #    puis le modèle
      - run: python -m pytest                  # 6. les tests
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    needs: test                        # seulement si le job test est vert
    runs-on: ubuntu-latest
    permissions:
      contents: read                   # lire le code
      packages: write                  # publier sur ghcr.io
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
| lien du run (onglet Actions) | https://github.com/HajarSmh/MaintainAI_CI-DI/actions |
| durée | Environ 2 min 50 s. Le run du tag `v0.5.1` a duré 3 min 4 s (`test` : 1 min 42 s, `image` : 1 min 14 s). |
| étape en échec | `docker push` : GitHub a refusé la publication (`denied`) avant la correction des permissions. |
| étapes et job « skipped » | La publication est ignorée sans tag `v*`. Le job `image` est ignoré si `test` échoue. |
| tests en échec (journal de l'étape rouge) | En local, avant les sprints : `test_workflow_lints_tests_and_builds_the_image`, `test_image_is_built_only_after_green_tests`, `test_image_is_published_only_for_version_tags_without_a_written_password` et les 5 tests de `tests/test_monitoring.py`. |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide. GitHub lit les workflows uniquement dans `.github/workflows/`, à la racine du dépôt.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Parce que rouge signifie qu'une vérification a échoué. On risque de mettre du code cassé dans `main`.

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
| normaux | `python -m maintai.simulate --key "$MAINTAI_API_KEY"` | `temperature_c` : écart `0.02` (`ok`), `vibration_mm_s` : `0.06`, `load_pct` : `0.02`, `runtime_hours` : `0.12` — Pas de dérive | `0` |
| puis plus chauds | `python -m maintai.simulate --key "$MAINTAI_API_KEY" --hotter 15 --seed 2` | `temperature_c` : écart `0.76` (`DÉRIVE`), `vibration_mm_s` : `0.03`, `load_pct` : `0.04`, `runtime_hours` : `0.13` — Dérive sur : `temperature_c` | `1` |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

Lien : `https://github.com/HajarSmh/MaintainAI_CI-DI/actions`. Durée : environ 3 minutes. Résultat : vert, les jobs `test` et `image` ont réussi.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/HajarSmh/maintai:v0.5.0
```

Sur le PC de déploiement, sortie de `docker compose ps` :

```
NAME                 IMAGE                                  COMMAND                  SERVICE   CREATED         STATUS         PORTS
maintai-prod-api-1   ghcr.io/HajarSmh/maintai:v0.5.0   "uvicorn maintai.api…"   api       6 seconds ago   Up 5 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/HajarSmh/maintai:v0.5.0   "python -m streamlit…"   ui        6 seconds ago   Up 5 seconds   8000/tcp, 0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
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

Ici, le journal contient seulement les relevés chauds. Au sprint 2, il contenait aussi 50 relevés normaux, qui faisaient baisser la moyenne.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/HajarSmh/maintai:v0.5.0` | `0.5.0` | `35.6s` (téléchargement + démarrage) |
| version 2 | `ghcr.io/HajarSmh/maintai:v0.5.1` | `0.5.0` (`__version__` n'avait pas été modifié) | `27.588s` (téléchargement + démarrage) |
| retour arrière | `ghcr.io/HajarSmh/maintai:v0.5.0` | `0.5.0` | `1.277s` (image déjà sur le PC) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, le fichier `compose.yaml`, un fichier `.env`, le dossier `models/` et le fichier `data/sensors.csv`. Il n'y a pas besoin du code source, ni de Python, ni des outils d'entraînement et de test.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Sur nos PC et sur GitHub | Sur un cluster Kubernetes | Dans le cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | Outils gratuits et compte GitHub (gratuit dans certaines limites) | Un cluster Kubernetes et Kubeflow à installer et maintenir | Un abonnement Azure, payé selon l'usage |
| Suivi des expériences | MLflow | Outils intégrés à Kubeflow (ML Metadata, Katib, TensorBoard) | Azure ML Studio |
| Pipeline d'entraînement planifié | GitHub Actions avec `on: schedule` | Kubeflow Pipelines | Azure ML Pipelines |
| Mise en service du modèle | Image Docker, API FastAPI et interface Streamlit | KServe sur Kubernetes | Endpoints Azure ML |
| Surveillance | Journaux, `/stats` et `maintai.drift` | Prometheus et Grafana | Model Monitor et Application Insights |
| Quand ça vaut la complexité | Petit ou moyen projet, petite équipe | Plusieurs équipes qui utilisent déjà Kubernetes | Entreprise qui utilise déjà Azure |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Je recommande de garder notre chaîne actuelle : elle est simple, peu coûteuse et suffisante pour notre modèle. Je passerais à Kubeflow ou Azure ML avec beaucoup de modèles, des entraînements lourds ou de fortes exigences de sécurité.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est téléchargée depuis `ghcr.io`, et le modèle vient de l'artefact `maintai-modele` produit par GitHub Actions. Pour revenir en arrière, on remet l'ancien tag dans `.env`, puis on lance `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie le style du code, l'entraînement, les tests et la construction de l'image Docker. Elle ne vérifie pas les données réelles, la dérive, la charge ni la configuration du PC de déploiement.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Pour publier seulement les versions choisies, et ne pas remplir le registre d'images intermédiaires.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   GitHub Actions crée automatiquement un jeton temporaire, `GITHUB_TOKEN`. La permission `packages: write` l'autorise à publier l'image.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le 3e niveau, la surveillance des données avec `maintai.drift`. Il peut signaler que les données reçues ont changé, mais il ne prouve pas à lui seul que les prédictions sont fausses.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/HajarSmh/MaintainAI_CI-DI
- La CI est verte sur la pull request : 
- Le tag `tp7` existe sur GitHub :
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

Tout est clair.