# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** Samouh · Benchakroun · Halal · Bounjoume  ·  **Membres :** Imane Benchakroun ·  **Date :** 09/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Hello from Docker!

Client:
 Version:           29.1.3
Server: Docker Desktop 4.55.0 (213807)
 Engine:
  Version:          29.1.3
```

Dernière ligne de `python -m pytest` après la mise en place :

```
============= 5 failed, 33 passed, 4 warnings in 44.83s ==============
```

Les 5 échecs sont dans `tests/test_docker.py` : le `Dockerfile` ne contient que des commentaires,
le `.dockerignore` ne contient pas encore `data/`, `models/`, `.env`..., `compose.yaml` n'a ni le
volume du modèle ni le service `ui`, et `ui/app.py` ne lit pas encore `MAINTAI_API_URL`.

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   L'image est le paquet figé construit à partir du Dockerfile : le système, Python, les
   bibliothèques et le code. Le conteneur est une copie de l'image qui tourne, isolée (ses
   fichiers, son réseau). Avec une seule image, on peut lancer plusieurs conteneurs.
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   Docker réutilise les couches jusqu'à la première qui change. Les bibliothèques changent
   rarement et leur installation est lente ; le code change souvent. En installant les
   bibliothèques d'abord, une modification du code ne relance pas `pip install` : le build reste rapide.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   Le modèle a été entraîné avec scikit-learn 1.8.0. Pour le relire sans
   `InconsistentVersionWarning` (TP4), l'image doit avoir exactement la même version.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   L'image sert seulement à faire tourner l'API et l'interface. On n'y entraîne pas de modèle
   (MLflow), on n'y versionne pas de données (DVC) et on n'y lance pas de tests (pytest).
   Les ajouter rendrait l'image plus lourde et plus longue à construire, pour rien.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
FROM python:3.11-slim
WORKDIR /app

# Les bibliothèques d'abord : cette étape lente reste en cache
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# Le code ensuite : il change souvent
COPY maintai ./maintai
COPY ui ./ui

# Où trouver le modèle et les données (montés au lancement par des volumes)
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv

EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 226,4 s (dont 150,7 s pour `pip install`) | 1,13 GB |
| après une modification de `maintai/predict.py` | 3,6 s | 1,13 GB |

Que signifie `CACHED` dans le journal du second build ?

`CACHED` veut dire que Docker a réutilisé la couche déjà construite au lieu de la refaire.
Au second build, `WORKDIR`, `COPY requirements-docker.txt` et `RUN pip install` sont `CACHED` :
les bibliothèques n'ont pas été réinstallées. Seules les couches après le changement
(`COPY maintai` et `COPY ui`) ont été refaites. C'est pour cela que le build passe de 226 s à 3,6 s.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` (PowerShell : `${PWD}` remplace `%cd%`) :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | `{"status":"ok","model_loaded":true}` |
| `POST /v1/predict` sans clé | 401 : `{"detail":"Clé API absente ou invalide"}` |
| `POST /v1/predict` avec la clé | `{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T18:38:38Z"}` |

Relevé utilisé : `{"temperature_c": 72, "vibration_mm_s": 6, "load_pct": 85, "runtime_hours": 15000}`.
(Avec `releve.json`, qui contient `temperature_c: 500`, l'API répond 422 : la clé est acceptée,
mais la valeur dépasse la limite de 150 °C.)

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

`/health` répond `{"status":"ok","model_loaded":false}` et `/v1/predict` répond 503 :
`Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API`.
L'image contient seulement le code et les bibliothèques, pas le modèle (`models/` est dans le
`.dockerignore`). Sans le volume, le dossier `/app/models` du conteneur est vide : l'API tourne,
mais elle n'a pas de modèle pour prédire.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

`docker logs test` affiche `Uvicorn running on http://127.0.0.1:8000` : l'API a bien démarré.
Mais `http://localhost:8002/health` ne renvoie rien. Dans un conteneur, `127.0.0.1` veut dire
« ce conteneur seulement » : l'API refuse les connexions qui viennent de l'extérieur, y compris
celles que Docker transmet depuis le port 8002 du PC. Il faut écouter sur `0.0.0.0` (toutes les
adresses), comme dans le `CMD` du Dockerfile.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

```yaml
services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env                     # MAINTAI_API_KEY, comme au TP2
    ports:
      - "8000:8000"                    # PC:conteneur
    volumes:
      - ./models:/app/models:ro        # le modèle vient du PC, en lecture seule

  ui:
    image: maintai:0.4.0
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000 # l'API vue depuis ce conteneur : le nom du service
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

Modification de `ui/app.py` :

```python
url = st.text_input("URL de l'API", os.getenv("MAINTAI_API_URL", "http://localhost:8000"))
```

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   CREATED         STATUS         PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       4 seconds ago   Up 3 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        4 seconds ago   Up 2 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

La barre latérale affiche `http://api:8000`. Elle vient de la variable d'environnement
`MAINTAI_API_URL`, définie dans `compose.yaml` pour le service `ui`, et lue par
`os.getenv("MAINTAI_API_URL", ...)` dans `ui/app.py`. Avec la clé, « Prédire » affiche
`Probabilité de panne : 95 %` et `ALERTE : au-dessus du seuil 0.3`.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
> docker compose exec ui python -c "import httpx; print(httpx.get('http://api:8000/health').text)"
{"status":"ok","model_loaded":true}

> docker compose exec ui python -c "import httpx; print(httpx.get('http://localhost:8000/health').text)"
httpx.ConnectError: [Errno 111] Connection refused
```

Dans un conteneur, `localhost` veut dire « ce conteneur ». Le conteneur `ui` ne contient pas
l'API, donc personne n'écoute sur son port 8000 : connexion refusée. L'API est dans un autre
conteneur, qu'on joint par le nom du service, `api`, sur le réseau créé par Compose
(`tp6_default`). Dans le navigateur, `localhost:8000` marche, car `localhost` est alors le PC,
et Docker relie le port 8000 du PC au conteneur `api` (`ports: "8000:8000"`).

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
================== 38 passed, 4 warnings in 44.49s ===================
```

`docker compose down` supprime les deux conteneurs (`tp6-api-1`, `tp6-ui-1`) et le réseau
`tp6_default`. Il ne supprime pas l'image `maintai:0.4.0`, ni les dossiers `models/` et `data/`
du PC, qui étaient seulement montés dans les conteneurs.

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Le modèle n'est pas dans l'image : il arrive au lancement par un volume en lecture seule, ce qui
permet de changer de modèle sans reconstruire l'image. Le `.dockerignore` laisse dehors les
données, le modèle, le secret `.env`, les fichiers MLflow et DVC, l'environnement `.venv` et les
tests, pour garder une image légère, partageable et sans secret.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   Dans l'image (`docker build`) : Linux, Python 3.11, les bibliothèques de
   `requirements-docker.txt`, et le code (`maintai/`, `ui/`).
   Au lancement : le modèle (`models/`, par un volume `-v` ou `volumes:`), les données
   (`data/`, par un volume), et la clé API (`.env`, par `--env-file` ou `env_file:`).
2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   Une image se partage (avec l'équipe, sur un registre, sur un serveur). Toute personne qui a
   l'image pourrait lire la clé. En la donnant au lancement avec `--env-file .env`, la clé reste
   sur la machine qui lance le conteneur, et on peut la changer sans reconstruire l'image.
3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   Le code (Git, wheel), les données (DVC), le modèle (MLflow) et les versions exactes
   (`requirements.txt`) ne suffisent pas : il faut encore préparer une machine avec le bon Python
   et installer les bibliothèques. Docker ajoute l'environnement complet (système, Python 3.11,
   bibliothèques aux versions exactes) dans une image qui tourne pareil sur tout PC ou serveur
   qui a Docker.

## 8. Le rendu Git

- Lien de la pull request : …
- Le tag `tp6` existe sur GitHub : oui / non
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? oui / non

## 9. Ce qui reste flou

…
