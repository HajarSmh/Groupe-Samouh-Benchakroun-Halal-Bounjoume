# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** Groupe 5  ·  **Membres :** Oussama Bounjoume, Hajar Samouh, Benchakroune Imane, Halal Saad  ·  **Date :** 09/12/2026  **Heure:** 5:14

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Hello from Docker!
Server: Docker Engine - Community
 Version:           ...
 API version:       ...
 Go version:        go1.26.9
 OS/Arch:           linux/amd64
```

Dernière ligne de `python -m pytest` après la mise en place :

```
========================== 5 failed, 33 passed, 6 warnings in 6.90s ===========================
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   Une image (`maintai:0.4.0`, ~1,13 Go) est un paquet figé et immuable contenant le système, Python, les bibliothèques et le code ; un conteneur est une instance isolée en cours d'exécution créée à partir de cette image (avec son propre système de fichiers accessible, ses processus et son réseau).
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   Docker met en cache les couches tant qu'aucune instruction ni fichier d'entrée ne change ; placer l'installation des dépendances avant la copie du code (`maintai/` et `ui/`) permet de réutiliser la couche `pip install` (`CACHED`) lorsque seul le code applicatif est modifié.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   Figer `scikit-learn==1.8.0` garantit la compatibilité avec le modèle entraîné et évite les écarts ou avertissements de version lors du chargement/prédiction dans le conteneur.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   L'image de service est dédiée à l'exécution de l'API et de l'interface Streamlit : elle n'a pas besoin des outils d'entraînement/suivi (`mlflow`, `dvc`) ni des outils de test/build (`pytest`, `build`), ce qui garde l'image plus légère et ciblée.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.4.0 .

FROM python:3.11-slim

WORKDIR /app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY maintai ./maintai
COPY ui ./ui

ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv

EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 49.26s (`real 0m49.264s`) | 1.13GB |
| après une modification de `maintai/predict.py` | 0.77s (`real 0m0.774s`) | 1.13GB |

Que signifie `CACHED` dans le journal du second build ?

`CACHED` indique que Docker a réutilisé une couche déjà construite et inchangée depuis le cache local au lieu de la réexécuter (notamment `WORKDIR /app`, `COPY requirements-docker.txt .` et `RUN pip install --no-cache-dir -r requirements-docker.txt`).

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "$(pwd)/models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | `{"status":"ok","model_loaded":true}` |
| `POST /v1/predict` sans clé | `401` |
| `POST /v1/predict` avec la clé | `200` avec prédiction sur charge valide (ou `422` si un champ dépasse les bornes Pydantic, comme `temperature_c: 500` dans `releve.json`) |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

`/health` répond `{"status":"ok","model_loaded":false}` et `/v1/predict` renvoie `503` (sur une requête valide) car le dossier `/app/models` n'a pas été monté dans le conteneur et ne contient donc pas `model.joblib` / `model_info.json`.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

`docker logs test` affiche `Uvicorn running on http://127.0.0.1:8000`, mais `http://localhost:8002/health` échoue (`Connection reset by peer` / réponse vide) car `127.0.0.1` à l'intérieur du conteneur correspond uniquement à l'interface loopback du conteneur et n'accepte pas les connexions arrivant via le port publié `8002:8000`.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

```yaml
# MaintAI en deux conteneurs : l'API et l'interface Streamlit.
# Lancer : docker compose up --build      Arrêter : docker compose down

services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env                     # MAINTAI_API_KEY, comme au TP2
    ports:
      - "8000:8000"                    # PC:conteneur
    volumes:
      - ./models:/app/models:ro

  ui:
    image: maintai:0.4.0
    command:
      [
        "python",
        "-m",
        "streamlit",
        "run",
        "ui/app.py",
        "--server.address=0.0.0.0",
        "--server.port=8501",
        "--server.headless=true",
      ]
    environment:
      - MAINTAI_API_URL=http://api:8000
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   CREATED         STATUS         PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       7 seconds ago   Up 7 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        7 seconds ago   Up 7 seconds   8000/tcp, 0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

La barre latérale affiche `http://api:8000`, lue par `ui/app.py` via `os.getenv("MAINTAI_API_URL", "http://localhost:8000")` à partir de la variable d'environnement `MAINTAI_API_URL=http://api:8000` définie sur le service `ui` dans `compose.yaml`.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
{"status":"ok","model_loaded":true}
httpcore.ConnectError: [Errno 111] Connection refused
```

La seconde commande échoue car dans le conteneur `ui`, `localhost` désigne le conteneur `ui` lui-même (où aucun serveur n'écoute sur le port `8000`), alors que `http://api:8000` utilise le nom du service `api` résolu sur le réseau interne de Compose (`tp6_default`).

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
================================ 38 passed, 6 warnings in 7.96s =================================
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Nous emballons le code et les dépendances figées dans l'image `maintai:0.4.0` tout en excluant les données, modèles, secrets et fichiers locaux via `.dockerignore`. Les dossiers `models/` et `data/` sont montés en lecture seule et la clé API arrive via `.env` au lancement afin de garder l'image légère, réutilisable et sans secret.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   Dans l'image entrent le code (`maintai/`, `ui/`) et les bibliothèques (`requirements-docker.txt`) via `COPY` et `RUN pip install`. Au lancement arrivent le modèle (`-v .../models:/app/models:ro` ou `volumes`), les données (`-v .../data:/app/data:ro` ou `volumes`) et la clé API (`--env-file .env` ou `env_file: .env`).
2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   Une image peut être partagée ou stockée dans un registre ; y inscrire un secret exposerait la clé API et obligerait à reconstruire l'image pour la faire tourner.
3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   Docker ajoute l'environnement système et d'exécution complet (OS Linux, Python, ports, réseau et orchestration multi-conteneurs) empaqueté de façon reproductible dans une image et un fichier `compose.yaml`.

## 8. Le rendu Git

- Lien de la pull request : `https://github.com/HajarSmh/Groupe-Samouh-Benchakroun-Halal-Bounjoume/tree/dev`
- Le tag `tp6` existe sur GitHub : oui
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? non
- Also look in Assets folder for images about the actual streamlit page

## 9. Ce qui reste flou

Rien de particulier, l'enchaînement `Dockerfile` -> `docker run` -> `compose.yaml` -> `ADR 005` est clair.
