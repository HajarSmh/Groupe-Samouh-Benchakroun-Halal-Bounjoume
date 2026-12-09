# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 09/12/2026 17h45

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Client:
 Version:           29.1.3
 API version:       1.52
 Go version:        go1.25.5
 Git commit:        f52814d
 Built:             Fri Dec 12 14:51:52 2025
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.55.0 (213807)
 Engine:
  Version:          29.1.3
  API version:      1.52 (minimum version 1.44)
  Go version:       go1.25.5
  Git commit:       fbf3ed2
  Built:            Fri Dec 12 14:49:51 2025
  OS/Arch:          linux/amd64
  Experimental:     false
 containerd:
  Version:          v2.2.0
  GitCommit:        1c4457e00facac03ce1d75f7b6777a7a851e5c41
 runc:
  Version:          1.3.4
  GitCommit:        v1.3.4-0-gd6d73eb8
 docker-init:
  Version:          0.19.0
  GitCommit:        de40ad0
```
```
Hello from Docker!
This message shows that your installation appears to be working correctly.
```

Dernière ligne de `python -m pytest` après la mise en place :

```
========================= 5 failed, 33 passed, 10 warnings in 47.97s =============================
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   > L’image est un modèle figé. Le conteneur est une instance de cette image en cours d’exécution.
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   > Pour profiter du cache Docker et éviter de réinstaller les dépendances à chaque modification du code.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   > Pour garantir la compatibilité avec le modèle entraîné et éviter les erreurs de chargement.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   > Parce qu'ils ne sont pas nécessaires à l'exécution de l'API. Cela réduit la taille de l'image et ses dépendances.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.4.0 .

# 1. Image de départ : Linux + Python 3.11 (même version que sur nos PC), en version « slim »
FROM python:3.11-slim

# 2. Dossier de travail dans l'image
WORKDIR /app

# 3. Les bibliothèques d'abord (étape lente, mise en cache tant que la liste ne change pas)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# 4. Le code ensuite (change souvent, donc en dernier)
COPY maintai ./maintai
COPY ui ./ui

# 5. Où l'application cherche le modèle et les données (fournis au lancement par des volumes)
ENV MAINTAI_MODELS_DIR=/app/models
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv

# 6. Port de l'API dans le conteneur, et commande de démarrage :
#    --host 0.0.0.0 = écouter sur toutes les interfaces (127.0.0.1 serait invisible depuis le PC)
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 90,3 s| 1,13 GB (260 MB de contenu)|
| après une modification de `maintai/predict.py` | 3,3 s| 1,13 GB (260 MB de contenu)|

Que signifie `CACHED` dans le journal du second build ?

> CACHED signifie que Docker a réutilisé le résultat de cette étape du build précédent, parce que l'instruction et ses fichiers n'ont pas changé. Il ne refait que les étapes à partir de la première qui change. Les bibliothèques sont donc installées avant le code, qui change souvent.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | HTTP/1.1 200 OK |
| `POST /v1/predict` sans clé | HTTP/1.1 401 Unauthorized |
| `POST /v1/predict` avec la clé | {"failure_probability": 0.9553,"alert": true,"threshold": 0.3,"model_version": "2026-12-09T15:08:40Z"} |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?
> `/health` répond `200 OK` avec `{"status":"ok","model_loaded":false}`, et `/v1/predict` répond `503 Service Unavailable` (« Modèle non chargé »). L'API démarre, mais le modèle n'est pas dans l'image : `models/` est exclu par `.dockerignore`, car le modèle doit arriver au lancement par un volume. Sans `-v`, le dossier `/app/models` du conteneur est vide, donc il n'y a rien à charger.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

> `docker logs test` affiche `Uvicorn running on http://127.0.0.1:8000`, donc l'application démarre normalement. Mais `curl http://localhost:8002/health` échoue avec `curl: (56) Recv failure: Connection was aborted` : aucune réponse. Dans un conteneur, `127.0.0.1` veut dire « ce conteneur seulement ». Le trafic envoyé par `-p 8002:8000` arrive par l'interface réseau du conteneur, pas par sa boucle locale, et uvicorn ne l'écoute pas. Avec `--host 0.0.0.0`, uvicorn écoute sur toutes les interfaces, dont celle que Docker relie au PC.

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
      - ./models:/app/models:ro        # le modèle vient du PC, en lecture seule

  ui:
    image: maintai:0.4.0               # la même image que l'API, une autre commande
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000 # l'API vue depuis ce conteneur : le nom du service
    ports:
      - "8501:8501"                    # PC:conteneur
    volumes:
      - ./data:/app/data:ro            # les données du PC, en lecture seule
    depends_on:
      - api
```

Sortie de `docker compose ps` :

```
NAME                 IMAGE           COMMAND                  SERVICE   CREATED         STATUS         PORTS
hajar_samouh-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       7 seconds ago   Up 7 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
hajar_samouh-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        7 seconds ago   Up 7 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

> La barre latérale affiche `http://api:8000`. Cette valeur vient de la variable d'environnement `MAINTAI_API_URL`, définie dans le service `ui` de `compose.yaml` et lue dans `ui/app.py` par `os.getenv("MAINTAI_API_URL", "http://localhost:8000")`. Sans la variable, c'est la valeur par défaut `localhost` qui s'afficherait.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
(Hajar_Samouh) PS C:\Users\PC\Desktop\Groupe App Intelligente\Tps\Tp6\Hajar_Samouh> docker compose exec ui python -c "import httpx; print(httpx.get('http://api:8000/health').text)"
{"status":"ok","model_loaded":true}
(Hajar_Samouh) PS C:\Users\PC\Desktop\Groupe App Intelligente\Tps\Tp6\Hajar_Samouh> docker compose exec ui python -c "import httpx; print(httpx.get('http://localhost:8000/health').text)"
Traceback (most recent call last):
  File "/usr/local/lib/python3.11/site-packages/httpx/_transports/default.py", line 101, in map_httpcore_exceptions
    yield
  File "/usr/local/lib/python3.11/site-packages/httpx/_transports/default.py", line 250, in handle_request
    resp = self._pool.handle_request(req)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpcore/_sync/connection_pool.py", line 256, in handle_request
    raise exc from None
  File "/usr/local/lib/python3.11/site-packages/httpcore/_sync/connection_pool.py", line 236, in handle_request
    response = connection.handle_request(
               ^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpcore/_sync/connection.py", line 101, in handle_request
    raise exc
  File "/usr/local/lib/python3.11/site-packages/httpcore/_sync/connection.py", line 78, in handle_request
    stream = self._connect(request)
             ^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpcore/_sync/connection.py", line 124, in _connect
    stream = self._network_backend.connect_tcp(**kwargs)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpcore/_backends/sync.py", line 207, in connect_tcp
    with map_exceptions(exc_map):
  File "/usr/local/lib/python3.11/contextlib.py", line 158, in __exit__
    self.gen.throw(typ, value, traceback)
  File "/usr/local/lib/python3.11/site-packages/httpcore/_exceptions.py", line 14, in map_exceptions
    raise to_exc(exc) from exc
httpcore.ConnectError: [Errno 111] Connection refused

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/usr/local/lib/python3.11/site-packages/httpx/_api.py", line 195, in get
    return request(
           ^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_api.py", line 109, in request
    return client.request(
           ^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_client.py", line 825, in request
    return self.send(request, auth=auth, follow_redirects=follow_redirects)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_client.py", line 914, in send
    response = self._send_handling_auth(
               ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_client.py", line 942, in _send_handling_auth
    response = self._send_handling_redirects(
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_client.py", line 979, in _send_handling_redirects
    response = self._send_single_request(request)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_client.py", line 1014, in _send_single_request
    response = transport.handle_request(request)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/site-packages/httpx/_transports/default.py", line 249, in handle_request
    with map_httpcore_exceptions():
  File "/usr/local/lib/python3.11/contextlib.py", line 158, in __exit__
    self.gen.throw(typ, value, traceback)
  File "/usr/local/lib/python3.11/site-packages/httpx/_transports/default.py", line 118, in map_httpcore_exceptions
    raise mapped_exc(message) from exc
httpx.ConnectError: [Errno 111] Connection refused
```

Dans Compose, chaque service se joint aux autres par son nom, sur un réseau commun. `localhost` désigne toujours le conteneur lui-même : dans `ui`, il n'y a aucune API sur le port 8000. Dans le navigateur du PC, `localhost:8000` marche parce que le port 8000 de l'API est publié (`ports: "8000:8000"`).

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
================================ 38 passed, 10 warnings in 20.69s ================================
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

> Le modèle n'est pas dans l'image : il arrive au lancement par un volume en lecture seule (`./models:/app/models:ro`), de même que les données, et la clé arrive par `--env-file`. `.dockerignore` laisse dehors `.venv/`, `data/`, `models/`, `.env`, `mlflow.db`, `mlruns/`, `.dvc/`, `tests/` et `.git/`, pour garder l'image légère, reproductible et sans secret.


## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   > Dans l'image, par `docker build` : Linux, Python 3.11, les bibliothèques aux versions figées (`requirements-docker.txt`), le code `maintai/` et `ui/`. Au lancement : le modèle (`models/`, volume), les données (`data/`, volume), la clé API (`--env-file .env` ou `env_file:`) et l'URL de l'API (variable `MAINTAI_API_URL`).

2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   > Une image se partage (registre, autres PC) et son contenu est lisible, y compris dans les couches. Un secret doit donc arriver au lancement, et `.env` est exclu par `.dockerignore` et par Git.

3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   > Le TP4 livre le code (wheel) et le TP5 trace les entraînements et versionne les données. Docker ajoute l'environnement d'exécution complet (système, Python, bibliothèques figées), qui tourne de la même façon sur tout PC ou serveur équipé de Docker, sans `.venv` à préparer.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/HajarSmh/Groupe-Samouh-Benchakroun-Halal-Bounjoume/tree/dev/Tps/Tp6/Hajar_Samouh
- Le tag `tp6` existe sur GitHub : oui / non
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

Tout est clair
