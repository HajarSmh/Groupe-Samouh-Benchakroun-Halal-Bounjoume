# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** Samouh · Benchakroun · Halal · Bounjoume  ·  **Membres :** Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume  ·  **Date :** 18/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt. Il a été déplacé depuis
`Tps/Tp7/Benchakroun_Imane/TP7/.github/` : GitHub ne lit les workflows qu'à la racine.

Dernière ligne de `python -m pytest` après la mise en place :

```
============= 10 failed, 40 passed, 4 warnings in 69.48s (0:01:09) =============
```

Avant le déplacement de `.github`, 10 échecs : les 5 tests de `test_ci.py` qui lisent `ci.yml`
(« GitHub ne lit que ...\.github\workflows\ci.yml : déplacez le dossier .github à la racine du
dépôt ») et les 5 tests de `test_monitoring.py` (sprint 2).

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
    working-directory: Tps/Tp7/Benchakroun_Imane/TP7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: Tps/Tp7/Benchakroun_Imane/TP7/requirements.txt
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
            Tps/Tp7/Benchakroun_Imane/TP7/models/
            Tps/Tp7/Benchakroun_Imane/TP7/data/sensors.csv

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

Sur le PC, après le sprint 1 : `5 failed, 45 passed` (seuls les tests de `test_monitoring.py`).
Un premier essai donnait `6 failed` : `working-directory` contenait `Imane_Benchakroun` au lieu de
`Benchakroun_Imane`, détecté par `test_workflow_works_in_the_project_folder`.

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/FiddelMyStick/MaintainAI_CI-DI/actions |
| durée | environ 2 min 50 s ; 3 min 4 s pour le run du tag `v0.5.1` (`test` : 1 min 42 s, `image` : 1 min 14 s) |
| étape en échec | `docker push "$IMAGE"` (`error from registry: denied`), à la première publication sur ghcr.io, avant le réglage des permissions |
| étapes et job « skipped » | l'étape « Publier l'image » est `skipped` quand le run ne vient pas d'un tag `v*` ; le job `image` est `skipped` quand `test` échoue (`needs: test`) |
| tests en échec (journal de l'étape rouge) | avant les sprints 1 et 2 : `test_workflow_lints_tests_and_builds_the_image`, `test_image_is_built_only_after_green_tests`, `test_image_is_published_only_for_version_tags_without_a_written_password`, et les 5 tests de `tests/test_monitoring.py` |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide : aucun run ne démarre. GitHub ne lit les workflows que dans
`.github/workflows/` **à la racine du dépôt** ; dans un sous-dossier, le fichier `ci.yml` est un
fichier comme un autre. C'était le cas dans notre dépôt avant le déplacement.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Un run rouge veut dire qu'une étape a échoué : style, entraînement, tests ou construction de
l'image. En fusionnant, on mettrait du code cassé sur `main`, la branche qui doit toujours passer
les tests, et c'est elle qui sert à publier l'image et à déployer.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-12-23 16:51:46,176 INFO POST /v1/predict 200 47.6 ms
api-1  | 2026-12-23 16:51:46,244 INFO POST /v1/predict 200 65.8 ms
api-1  | 2026-12-23 16:52:05,555 INFO GET /stats 200 4.3 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":101,"errors":0,"mean_latency_ms":51.1,"by_status":{"200":101}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key TP7` | 50 relevés ; temperature_c 0.02, vibration_mm_s 0.06, load_pct 0.02, runtime_hours 0.12 : « Pas de dérive. » | 0 |
| puis plus chauds | `simulate --key TP7 --hotter 15 --seed 2` | 100 relevés ; **temperature_c 0.76 DÉRIVE**, vibration_mm_s 0.03, load_pct 0.04, runtime_hours 0.13 | 1 |

`simulate` annonce 10 alertes sur les relevés normaux et 19 sur les relevés plus chauds.

Le run de la pull request après le sprint 2 : lien, durée, résultat.

Run vert : https://github.com/FiddelMyStick/MaintainAI_CI-DI/actions, environ 2 min 50 s à
3 min 4 s, jobs `test` et `image` en `Success`.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/fiddelmystick/maintai:v0.5.0
```

Sur le PC de déploiement (prénom du membre : Oussama), sortie de `docker compose ps` :

```
NAME                 IMAGE                                  COMMAND                  SERVICE   CREATED         STATUS         PORTS
maintai-prod-api-1   ghcr.io/fiddelmystick/maintai:v0.5.0   "uvicorn maintai.api…"   api       6 seconds ago   Up 5 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/fiddelmystick/maintai:v0.5.0   "python -m streamlit…"   ui        6 seconds ago   Up 5 seconds   8000/tcp, 0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` (vérifié sur `http://localhost:8000/health`) | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://<IP>:8501` | interface MaintAI accessible sur le port 8501 |
| `simulate --url ... --hotter 15` | `http://localhost:8000`, `--hotter 15` | `50 relevés envoyés à http://localhost:8000 : 16 alertes` |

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

`drift` compare la moyenne de **tous** les relevés reçus à celle de l'entraînement. Au sprint 2,
le journal contenait 50 relevés normaux puis 50 chauds : la moyenne des 100 relevés n'est
décalée que d'environ +7,5 °C, d'où un écart de 0.76. Sur le PC de déploiement, l'API ne reçoit
que les relevés chauds : leur moyenne est décalée de +15 °C, soit environ 1,5 écart-type.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/fiddelmystick/maintai:v0.5.0` | 0.5.0 | 35,6 s (premier téléchargement + démarrage) |
| version 2 | `ghcr.io/fiddelmystick/maintai:v0.5.1` | 0.5.0 (le commit tagué `v0.5.1` avait encore `__version__ = "0.5.0"`) | 27,6 s (dont 25,8 s de téléchargement) |
| retour arrière | `ghcr.io/fiddelmystick/maintai:v0.5.0` | 0.5.0 | 1,3 s (image déjà en cache) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut : Docker, le fichier `compose.yaml` de `deploy/`, un `.env` écrit à la main
(`MAINTAI_IMAGE` et la clé API), et le modèle (`models/`) avec les données (`data/`) produits par
le run de la CI (artefact `maintai-modele`).
Il n'y a pas : Python, le `.venv`, le code source, le dépôt Git, ni le `Dockerfile` : l'image est
téléchargée depuis ghcr.io, pas construite.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | nos PC, les machines de GitHub, n'importe quel PC avec Docker | un cluster Kubernetes (chez nous ou dans un cloud) | le cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | outils gratuits et open source ; GitHub Actions gratuit dans une limite de minutes | installer et maintenir un cluster Kubernetes et Kubeflow : gros travail d'administration | un abonnement Azure : on paie le calcul, le stockage et les points de terminaison ; rien à installer |
| Suivi des expériences | MLflow (local, `mlflow.db`) | Kubeflow Pipelines garde les runs ; souvent couplé à MLflow | intégré (jobs et métriques ; compatible MLflow) |
| Pipeline d'entraînement planifié | à écrire nous-mêmes (cron GitHub Actions, scripts) | Kubeflow Pipelines : étapes en conteneurs, planifiables | pipelines et planifications intégrés |
| Mise en service du modèle | image Docker + `compose.yaml`, déployée à la main ; retour arrière par une ligne du `.env` | KServe : mise à l'échelle automatique sur Kubernetes | points de terminaison gérés (en ligne ou par lots), versions et trafic réparti |
| Surveillance | à la main : journal, `/stats`, `python -m maintai.drift` | métriques Kubernetes ; dérive à ajouter avec d'autres outils | surveillance des modèles intégrée (dérive des données, alertes) |
| Quand ça vaut la complexité | petite équipe, un ou quelques modèles, peu de budget | nombreux modèles, équipe qui maîtrise déjà Kubernetes, besoin de rester hors d'un cloud précis | entreprise déjà sur Azure, besoin de sécurité, de conformité et d'échelle sans gérer d'infrastructure |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Nous gardons notre chaîne : un seul modèle, une petite équipe, un déploiement sur une machine,
et des outils gratuits que nous comprenons de bout en bout. Nous changerions d'avis si MaintAI
devait servir beaucoup d'usines (plusieurs serveurs, mise à l'échelle automatique), gérer
plusieurs modèles réentraînés régulièrement, ou répondre à des exigences de sécurité et de
disponibilité : Azure ML si l'entreprise est déjà sur Azure, Kubeflow si elle a déjà une
équipe Kubernetes.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est publiée sur ghcr.io par la CI pour chaque tag `v*` et téléchargée par Docker Compose,
tandis que le modèle vient de l'artefact du même run et est monté par un volume. La version en
service est une ligne du `.env` (`MAINTAI_IMAGE`) : revenir en arrière, c'est remettre l'ancien
tag et relancer `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie, sur une machine neuve, que le projet s'installe, respecte le style (ruff),
   s'entraîne, passe les tests et que l'image se construit. Elle ne vérifie pas que le modèle
   est bon sur les vraies données des machines, que l'API tourne bien en production, ni ce que
   les tests ne testent pas.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag marque une version choisie et testée, avec un nom stable (`v0.5.0`) qu'on peut
   déployer et remettre en service. Publier à chaque push remplirait le registre d'images sans
   nom clair, et une version non voulue pourrait partir en production.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   De `secrets.GITHUB_TOKEN` : un jeton temporaire créé par GitHub pour chaque run, valable
   seulement pendant le run, avec les droits donnés par `permissions` (`packages: write`).
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le troisième, la surveillance du modèle : le journal des prédictions et
   `python -m maintai.drift`. `/health` dit seulement que le service répond ; `/stats` et le
   journal disent que les requêtes réussissent (code 200), pas que les réponses sont justes.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/FiddelMyStick/MaintainAI_CI-DI
- La CI est verte sur la pull request : oui
- Le tag `tp7` existe sur GitHub : non (tags `v0.5.0` et `v0.5.1`)
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

