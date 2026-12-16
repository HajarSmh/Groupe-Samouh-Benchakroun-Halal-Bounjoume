# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Author :** Bounjoume Oussama  ·  **Membres :** Oussama Bounjoume, Hajar Samouh, Benchakroune Imane, Halal Saad  ·  **Date :** 2026-12-16 **Heure :** 6:19PM

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml` (à la racine du dépôt Git, tandis que le dossier du projet se trouve dans `TP/TP7`).

Dernière ligne de `python -m pytest` après la mise en place :

```
=================================================================== 8 failed, 42 passed, 6 warnings in 6.39s ===================================================================
```

Dépôt de test CI/CD et GHCR : [https://github.com/FiddelMyStick/MaintainAI_CI-DI](https://github.com/FiddelMyStick/MaintainAI_CI-DI)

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
| lien du run (onglet Actions) | https://github.com/FiddelMyStick/MaintainAI_CI-DI/actions |
| durée | ~2m 50s (initial) / 3m 4s sur le run taggé `v0.5.1` (`test`: 1m 42s, `image`: 1m 14s) |
| étape en échec | `docker push "$IMAGE"` (`error from registry: denied`) lors de la première tentative de push sur GHCR avant ajustement des permissions |
| étapes et job « skipped » | L'étape de publication `docker push` est ignorée (`skipped`) lorsqu'il ne s'agit pas d'un tag `v*` ; le job `image` est ignoré si `test` échoue |
| tests en échec (journal de l'étape rouge) | Avant implémentation du sprint 1 et du sprint 2 en local : `test_workflow_lints_tests_and_builds_the_image`, `test_image_is_built_only_after_green_tests`, `test_image_is_published_only_for_version_tags_without_a_written_password`, et les 5 tests de `tests/test_monitoring.py` |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet **Actions** n'exécute pas le workflow (ou ne le détecte pas comme pipeline actif du dépôt), car GitHub Actions ne lit les fichiers de workflow que dans `.github/workflows/` à la **racine du dépôt**.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Fusionner une pull request rouge introduirait du code non conforme (erreurs de lint `ruff`, échecs de tests `pytest` ou échec de construction de l'image Docker) dans la branche principale, cassant l'intégrité du dépôt et la fiabilité des futures releases.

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

Run vert sur `https://github.com/FiddelMyStick/MaintainAI_CI-DI/actions` (durée ~2m 50s à 3m 4s selon l'exécution), `test` et `image` en `Success`.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/fiddelmystick/maintai:v0.5.0
```

Sur le PC de déploiement (prénom du membre : Oussama / `archer`), sortie de `docker compose ps` :

```
NAME                 IMAGE                                  COMMAND                  SERVICE   CREATED         STATUS         PORTS
maintai-prod-api-1   ghcr.io/fiddelmystick/maintai:v0.5.0   "uvicorn maintai.api…"   api       6 seconds ago   Up 5 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/fiddelmystick/maintai:v0.5.0   "python -m streamlit…"   ui        6 seconds ago   Up 5 seconds   8000/tcp, 0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` (vérifié sur `http://localhost:8000/health`) | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://<IP>:8501` (port `8501` exposé sur `maintai-prod-ui-1`) | Interface Streamlit MaintAI accessible sur le port `8501` |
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

Sur le déploiement `maintai-prod`, le journal `logs/predictions.jsonl` démarre vierge et ne contient que les relevés chauds (`--hotter 15`), alors qu'au sprint 2 les 50 relevés chauds s'ajoutaient à 50 relevés normaux déjà présents dans le journal (ce qui tirait la moyenne globale vers le bas).

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/fiddelmystick/maintai:v0.5.0` | `0.5.0` | `35.6s` (pull initial + démarrage) |
| version 2 | `ghcr.io/fiddelmystick/maintai:v0.5.1` | `0.5.0` (même `__version__` dans le commit taggé) | `27.588s` (`25.8s` pull + démarrage) |
| retour arrière | `ghcr.io/fiddelmystick/maintai:v0.5.0` | `0.5.0` | `1.277s` (image déjà en cache local) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker / Docker Compose, `deploy/compose.yaml`, un fichier `.env` configuré (`MAINTAI_IMAGE`, `MAINTAI_API_KEY`, `MAINTAI_CORS_ORIGINS`), ainsi que `models/` et `data/sensors.csv` issus de l'artefact `maintai-modele`. Il n'y a **pas** de code source cloné avec `build:`, ni d'environnement d'entraînement/test (`mlflow`, `dvc`, `pytest`, `ruff`, `build`) ni de secrets/modèles/données embarqués dans l'image Docker.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Machine locale / VM / runners GitHub Actions / registre GHCR | Cluster Kubernetes (on-premise ou cloud) | Cloud managé Microsoft Azure |
| Ce qu'il faut installer ou payer | Outils open source gratuits + compte GitHub (actions/GHCR gratuits dans les limites) | Cluster K8s + installation/maintenance de Kubeflow | Abonnement Azure payant à l'usage (compute, stockage, registres) |
| Suivi des expériences | MLflow (`mlflow.db` / `mlruns/`, `mlflow ui`) | Kubeflow Pipelines / ML Metadata / Katib / TensorBoard | Azure ML Studio / Experiments & Runs intégrés |
| Pipeline d'entraînement planifié | Workflows GitHub Actions (`on: schedule`, `workflow_dispatch`) ou scripts | Kubeflow Pipelines (DAGs sur Kubernetes) | Azure ML Pipelines & Jobs planifiés |
| Mise en service du modèle | Image Docker (`ghcr.io`) + volumes `models/` servis par FastAPI / Streamlit | KServe / déploiements Kubernetes | Managed Online Endpoints / Kubernetes endpoints Azure ML |
| Surveillance | Logs structurés, `/stats`, `predictions.jsonl` et `maintai.drift` | Métriques Prometheus/Grafana + logs K8s + composants dédiés | Azure ML Data Drift / Model Monitor + Application Insights |
| Quand ça vaut la complexité | Projets de taille petite à moyenne, équipes réduites, besoin de simplicité et maîtrise | Grandes plateformes ML multi-équipes déjà standardisées sur Kubernetes | Entreprises déjà sur Azure avec gouvernance, sécurité et scalabilité cloud |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Pour MaintAI aujourd'hui, je recommande de garder notre chaîne légère (**GitHub Actions + GHCR + Docker Compose + MLflow/DVC + `maintai.drift`**) : elle est simple à opérer, peu coûteuse et largement suffisante pour un modèle tabulaire léger. Je changerais d'avis vers Kubeflow ou Azure ML si le projet devait gérer de nombreux modèles en parallèle, des entraînements distribués lourds/planifiés fréquents, des exigences strictes de gouvernance/conformité cloud ou un passage à l'échelle multi-services nécessitant l'orchestration complète d'un cluster ou d'un cloud managé.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image Docker est publiée sur `ghcr.io` par GitHub Actions sur les tags `v*` puis téléchargée sur la machine cible via `MAINTAI_IMAGE` dans `.env` avec `deploy/compose.yaml`, tandis que `models/` et `data/sensors.csv` proviennent de l'artefact `maintai-modele` et sont montés en volumes. Pour revenir en arrière, il suffit de remettre l'ancien tag dans `MAINTAI_IMAGE` (`.env`) et de relancer `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie le style/lint (`ruff check`), l'entraînement du modèle, la suite de tests automatisés (`pytest`) et la construction de l'image Docker (`docker build`). Elle ne vérifie pas la qualité des données réelles de production à long terme, la dérive des données en conditions réelles, la charge/performance sous trafic réel ni la configuration réseau/sécurité de la machine de déploiement finale.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Pour éviter de polluer le registre `ghcr.io` avec des images intermédiaires instables à chaque commit ou pull request, et ne publier que des versions identifiées/marquées (`v0.5.0`, `v0.5.1`, etc.).
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   Il provient du jeton automatique `${{ secrets.GITHUB_TOKEN }}` fourni par GitHub Actions au runner, combiné à la permission `packages: write` du job `image`.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le **3e niveau** (surveillance du modèle / des données d'entrée via `logs/predictions.jsonl` et `python -m maintai.drift`), car `/health` (1er niveau) vérifie seulement que le service répond et que le modèle est chargé, et les logs/compteurs HTTP (2e niveau) montrent des requêtes valides (`200 OK`) sans détecter un décalage de distribution des capteurs ou une dégradation métier.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/FiddelMyStick/MaintainAI_CI-DI
- La CI est verte sur la pull request : oui
- Le tag `tp7` existe sur GitHub : oui (tags `v0.5.0` et `v0.5.1` poussés sur GitHub ; penser à créer/pousser le tag `tp7` sur le dépôt final de rendu)
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

L'organisation finale de la soumission entre le dépôt de test (`MaintainAI_CI-DI`) et le dépôt principal du cours, ainsi que la vérification des ports/pare-feu entre deux machines distinctes sur le réseau local.