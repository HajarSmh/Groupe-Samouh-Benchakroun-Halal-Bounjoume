# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

***Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 09/12/2026 17h32

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Hello from Docker!

Client:
 Version:           29.8.2
 API version:       1.56
 Go version:        go1.26.8
 Git commit:        7fc2dff
 Built:             Wed Sep 30 19:35:42 2026
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.95.0 (242831)
 Engine:
  Version:          29.8.2
  API version:      1.56 (minimum version 1.40)
  Go version:       go1.26.8
  Git commit:       8af9fe3
  Built:            Wed Sep 30 19:32:25 2026
  OS/Arch:          linux/amd64
  Experimental:     false
```

Dernière ligne de `python -m pytest` après la mise en place :

```
========================================================= 5 failed, 33 passed, 4 warnings in 50.57s ==========================================================
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   - Une image est un modèle figé contenant le code et les dépendances. Un conteneur est une instance de cette image en cours d'exécution, avec son propre environnement isolé.
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   - Pour profiter du cache Docker et éviter de réinstaller les dépendances à chaque modification du code, ce qui accélère la construction de l'image.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   - Pour garantir la même version que celle utilisée lors de l'entraînement du modèle et éviter les problèmes de compatibilité.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   - Parce qu'ils servent au développement et aux tests, pas à la prédiction. Leur exclusion rend l'image plus légère, plus rapide à construire et plus sécurisée.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
# 1. Image de départ : même version de Python que sur les PC, en version « slim »
FROM python:3.11-slim

# 2. Dossier de travail dans l'image
WORKDIR /app

# 3. Les bibliothèques d'abord (étape lente, mise en cache tant que la liste ne change pas)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# 4. Le code ensuite (change souvent, donc en dernier)
COPY maintai ./maintai
COPY ui ./ui

# 5. Où l'application cherche le modèle et les données (montés au lancement)
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv

# 6. Port de l'API et commande de démarrage (0.0.0.0 : écouter sur toutes les interfaces)
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 189,9 s (≈ 3 min 10 s) | 1,13 Go |
| après une modification de `maintai/predict.py` | 4,4 s | 1,13 Go |

Que signifie `CACHED` dans le journal du second build ?

- Docker réutilise les couches déjà construites lorsqu'elles n'ont pas changé. Ici, seule la couche COPY maintai et les suivantes ont été reconstruites, tandis que l'installation des dépendances est restée en cache (CACHED), ce qui accélère le build.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | {"status": "ok","model_loaded": true} |
| `POST /v1/predict` sans clé | {"detail": "Clé API absente ou invalide"} |
| `POST /v1/predict` avec la clé | 200	{  "failure_probability": 0.9553,  "alert": true,  "threshold": 0.3,  "model_version":"2026-12-09T14:16:18Z"}  |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

-Pour `/health`: 200	 {"status": "ok","model_loaded": false} , et pour `/v1/predict`: 503 Error: Service Unavailable{"detail": "Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API"} , le modèle n'est pas dans l'image, il arrive par le volume -v. Sans lui, /app/models est vide dans le conteneur : l'API démarre, mais n'a pas de modèle à charger.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

- `docker logs test` : Uvicorn running on http://127.0.0.1:8000 , et `http://localhost:8002/health` : curl: (52) Empty reply from server ,dans un conteneur, 127.0.0.1 veut dire « ce conteneur seulement ». Uvicorn n'écoute que sur sa boucle locale. Le trafic que Docker relaie depuis le PC arrive sur une autre interface du conteneur, donc n'est jamais reçu. Avec --host 0.0.0.0, uvicorn écoute sur toutes les interfaces, dont celle que Docker relie au PC.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

```yaml
services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8000:8000"
    volumes:
      - ./models:/app/models:ro

  ui:
    image: maintai:0.4.0
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000
    ports:
      - "8601:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

Sortie de `docker compose ps` :

```
NAME        IMAGE                                                                     COMMAND                  SERVICE   CREATED          STATUS          PORTStp6-api-1   sha256:33ae2a38b79a222a94bc56d19de55b804ee09e1dfe5cce41d2027bd678b27028   "uvicorn maintai.api…"   api       10 minutes ago   Up 10 minutes   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0                                                             "python -m streamlit…"   ui        34 seconds ago   Up 32 seconds   0.0.0.0:8601->8501/tcp, [::]:8601->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

- Elle affiche http://api:8000. Cette valeur vient de la variable d'environnement MAINTAI_API_URL, définie dans la section environment du service ui dans compose.yaml. Compose place les services sur un même réseau où chacun est joignable par son nom : api est le nom du service, résolu par le DNS interne de Compose.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
(.venv) PS C:\Users\dell\Desktop\GRP App Intelligente\Groupe-Samouh-Benchakroun-Halal-Bounjoume\Tps\Tp6\Halal_Saad\TP6> docker compose exec ui python -c "import urllib.request; print(urllib.request.urlopen('http://api:8000/health').read())"
b'{"status":"ok","model_loaded":true}'
(.venv) PS C:\Users\dell\Desktop\GRP App Intelligente\Groupe-Samouh-Benchakroun-Halal-Bounjoume\Tps\Tp6\Halal_Saad\TP6> docker compose exec ui python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/health').read())"
Traceback (most recent call last):
  File "/usr/local/lib/python3.11/urllib/request.py", line 1361, in do_open
    h.request(req.get_method(), req.selector, req.data, headers,
  File "/usr/local/lib/python3.11/http/client.py", line 1351, in request
    self._send_request(method, url, body, headers, encode_chunked)
  File "/usr/local/lib/python3.11/http/client.py", line 1397, in _send_request
    self.endheaders(body, encode_chunked=encode_chunked)
  File "/usr/local/lib/python3.11/http/client.py", line 1346, in endheaders
    self._send_output(message_body, encode_chunked=encode_chunked)
  File "/usr/local/lib/python3.11/http/client.py", line 1106, in _send_output
    self.send(msg)
  File "/usr/local/lib/python3.11/http/client.py", line 1044, in send
    self.connect()
  File "/usr/local/lib/python3.11/http/client.py", line 1010, in connect
    self.sock = self._create_connection(
                ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/socket.py", line 863, in create_connection
    raise exceptions[0]
  File "/usr/local/lib/python3.11/socket.py", line 848, in create_connection
    sock.connect(sa)
ConnectionRefusedError: [Errno 111] Connection refused

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/usr/local/lib/python3.11/urllib/request.py", line 216, in urlopen
    return opener.open(url, data, timeout)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/urllib/request.py", line 519, in open
    response = self._open(req, data)
               ^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/urllib/request.py", line 536, in _open
    result = self._call_chain(self.handle_open, protocol, protocol +
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/urllib/request.py", line 496, in _call_chain
    result = func(*args)
             ^^^^^^^^^^^
  File "/usr/local/lib/python3.11/urllib/request.py", line 1390, in http_open
    return self.do_open(http.client.HTTPConnection, req)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.11/urllib/request.py", line 1364, in do_open
    raise URLError(err)
urllib.error.URLError: <urlopen error [Errno 111] Connection refused>

What's next:
    Debug this Compose error with Gordon → docker ai "help me fix this compose error"
```

- La requête fonctionne avec `api`, car c'est le nom du conteneur de l'API. Avec `localhost`, elle échoue car il désigne le conteneur `ui` lui-même et non celui de l'API. Chaque conteneur doit utiliser le nom du service pour communiquer avec les autres.

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
========================================================= 38 passed, 4 warnings in 74.02s (0:01:14) ==========================================================
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

- On a MaintAI sous la forme d'une image Docker unique (python:3.11-slim, dépendances en versions exactes) qui contient le code mais ni le modèle, ni les données, ni la clé API, injectés au lancement par volumes et env_file, et nous orchestrons l'API et l'interface avec Docker Compose. Cette décision garantit un environnement identique sur toutes les machines, des rebuilds rapides grâce au cache, et évite de publier des secrets ou des fichiers lourds dans l'image.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   - L'image contient Python, les bibliothèques, le code et la configuration par défaut (FROM, RUN, COPY, ENV, CMD). Au lancement, on ajoute le modèle, les données, la clé API, les ports et l'URL de l'API grâce aux volumes et aux variables d'environnement.
2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   - Pour éviter de l'exposer aux personnes qui récupèrent l'image. Elle est conservée dans .env, ce qui permet aussi de la modifier sans reconstruire l'image.
3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   - Docker ajoute l'environnement d'exécution complet (Python, bibliothèques et système) dans une image versionnée. Cela garantit un fonctionnement identique sur différentes machines.

## 8. Le rendu Git

- Lien de la pull request : …
- Le tag `tp6` existe sur GitHub : oui / non
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? oui / non

## 9. Ce qui reste flou

Rien.
