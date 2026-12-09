# Exercices · Séance 8 : Docker et Docker Compose

**Auteur :** Oussama Bounjoume  ·  **Groupe :** Groupe 5  

## Exercice 1 — Quatre Dockerfile en panne

### Prédictions (avant exécution)

| Fichier | La différence | Build ? | Le conteneur reste lancé ? | `/health` répond ? | Test qui échoue |
| --- | --- | --- | --- | --- | --- |
| `Dockerfile_A` | `--host 127.0.0.1` au lieu de `0.0.0.0` dans le `CMD` | oui | oui | non (depuis l'hôte) | `test_api_listens_on_all_interfaces` |
| `Dockerfile_B` | `COPY ui ./ui` supprimé du Dockerfile | oui | oui (API) / non (`ui`) | oui | aucun (`test_docker.py` passe) |
| `Dockerfile_C` | `COPY maintai ./maintai_code` au lieu de `./maintai` | oui | non (erreur d'import au démarrage) | non | aucun (`test_docker.py` passe) |
| `Dockerfile_D` | `COPY maintai` et `COPY ui` placés avant `RUN pip install` | oui | oui | oui | aucun (`test_docker.py` passe) |

### Preuves (sorties observées)

* **`Dockerfile_A` :**
  * `pytest` : `1 failed, 5 passed` (`test_api_listens_on_all_interfaces`)
  * `docker ps -a` : `Up ... 0.0.0.0:8002->8000/tcp`
  * `docker logs exo` : `INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)` (curl renvoie `Connection reset by peer`)
* **`Dockerfile_B` :**
  * `pytest` : `6 passed`
  * `docker ps -a` / `docker compose ps -a` : `tp6-api-1` `Up`, `tp6-ui-1` `Exited (2)`
  * `docker compose logs ui` : `Error: Invalid value: File does not exist: ui/app.py`
* **`Dockerfile_C` :**
  * `pytest` : `6 passed`
  * `docker ps -a` : `Exited (1)`
  * `docker logs exo` : `ModuleNotFoundError: No module named 'maintai'` (le dossier a été copié dans `/app/maintai_code` au lieu de `/app/maintai`)
* **`Dockerfile_D` :**
  * `pytest` : `6 passed`
  * `docker ps -a` : `Up ... 0.0.0.0:8002->8000/tcp`
  * `docker logs exo` : `INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)`

### Réflexion

* **Deux erreurs qui laissent les tests verts :** `Dockerfile_B` (oubli de `COPY ui ./ui`) et `Dockerfile_C` (`COPY maintai ./maintai_code` au lieu de `./maintai`) — ainsi que `Dockerfile_D`. `test_docker.py` vérifie uniquement quelques motifs statiques dans le texte du `Dockerfile` (`FROM python:3.11`, `pip install` avant `COPY maintai`, `0.0.0.0` et `8000` dans `CMD`) sans démarrer le conteneur ni vérifier que `ui/app.py` est copié ou que le dossier cible est bien `./maintai`.
* **L'erreur qui ne casse rien aujourd'hui mais fait perdre du temps :** `Dockerfile_D` (placer `COPY maintai` et `COPY ui` avant `RUN pip install --no-cache-dir -r requirements-docker.txt`). Le conteneur démarre et fonctionne normalement, mais à chaque modification du code Python, Docker invalide le cache et réinstalle toutes les bibliothèques.

## Exercice 2 — Le cache, chronométré

### Prédictions (avant exécution)

1. Modification de `maintai/predict.py` : Docker reprend à partir de l'étape `[5/6] COPY maintai ./maintai`. Le build durera quelques secondes (~1 s).
2. Modification de `requirements-docker.txt` : Docker reprend dès `[3/6] COPY requirements-docker.txt .` et refait `[4/6] RUN pip install ...`. Le build durera plusieurs dizaines de secondes (~25–45 s).
3. Avec `Dockerfile_D` + modification de `maintai/predict.py` : Docker refait la copie du code puis toute l'installation `pip install`. Le build sera aussi long qu'un build à froid.

### Preuves (durées et étapes `CACHED`)

| Cas | Durée (`Building ...s FINISHED`) | Étapes marquées `CACHED` |
| --- | --- | --- |
| 1. `# exercice 2` dans `maintai/predict.py` | `0.8s` | `[2/6] WORKDIR /app`, `[3/6] COPY requirements-docker.txt .`, `[4/6] RUN pip install --no-cache-dir -r requirements-docker.txt` |
| 2. `# exercice 2` dans `requirements-docker.txt` | `26.4s` | `[2/6] WORKDIR /app` uniquement |
| 3. `Dockerfile_D` + `# exercice 2` dans `maintai/predict.py` | `27.1s` | `[2/6] WORKDIR /app` uniquement |

### Réflexion

* **Pourquoi tout se réinstalle à l'étape 2 malgré un simple commentaire :** Docker calcule une empreinte (checksum) sur le contenu brut du fichier copié, pas sur son sens Python ou pip. Dès qu'un octet change dans `requirements-docker.txt`, la couche `[3/6]` change d'empreinte, ce qui invalide automatiquement toutes les couches suivantes (`[4/6]`, `[5/6]`, `[6/6]`).
* **Pourquoi copier les bibliothèques avant le code :** Les dépendances changent rarement alors que le code change souvent. En mettant `requirements-docker.txt` et `pip install` en premier (0.8 s au rebuild contre ~27 s avec `Dockerfile_D`), on économise ~26 secondes à chaque build pendant le développement.

## Exercice 3 — La clé dans l'image ?

### Prédictions (avant exécution)

| Cas | Les fichiers | `.env` dans l'image ? |
| --- | --- | --- |
| 1 | `COPY . .` à la place des deux `COPY` du code ; `.dockerignore` d'origine | non |
| 2 | `COPY . .` ; la ligne `.env` retirée de `.dockerignore` | oui |
| 3 | les deux `COPY` d'origine ; la ligne `.env` retirée de `.dockerignore` | non |

### Preuves (`ls -A /app` et `cat /app/.env`)

* **Cas 1 :**
  * `ls -A /app` : `COMPTE_RENDU.md Dockerfile README.md compose.yaml docs maintai pyproject.toml pytest.ini releve.json requirements-docker.txt requirements.txt ui web` (pas de `.env`)
  * `cat /app/.env` : `cat: /app/.env: No such file or directory`
* **Cas 2 :**
  * `ls -A /app` : `.env COMPTE_RENDU.md Dockerfile ... maintai ... ui web`
  * `cat /app/.env` : `MAINTAI_API_KEY=01234567899876543210`
* **Cas 3 :**
  * `ls -A /app` : `maintai requirements-docker.txt ui`
  * `cat /app/.env` : `cat: /app/.env: No such file or directory`

### Réflexion

* **Dans quel cas la clé fuit-elle et quelles sont les deux erreurs :** La clé fuit uniquement dans le **cas 2**. Il faut deux erreurs combinées : un `COPY . .` trop large (au lieu de cibler uniquement `maintai` et `ui`) **et** l'oubli de `.env` dans `.dockerignore`.
* **Si l'image du cas 2 est poussée sur un registre public :** N'importe qui sur Internet peut faire `docker pull` et lire `/app/.env` (ou inspecter les couches de l'image). Supprimer l'image du registre **ne suffit pas** car quelqu'un a déjà pu la télécharger ou la mettre en cache : il faut impérativement **révoquer et régénérer immédiatement** la clé `MAINTAI_API_KEY`.

## Exercice 4 — Le modèle change, le conteneur non

### Prédictions (avant exécution)

* Juste après `python -m maintai.train --model forest` (sans redémarrer le conteneur) : `model_version` **ne change pas** tout de suite, car le modèle est chargé en mémoire au démarrage de FastAPI.
* Après `docker compose restart api` : `model_version` **change** pour prendre l'horodatage du nouveau modèle entraîné.

### Preuves (réponses de l'API et interruption)

1. **Avant ré-entraînement (régression logistique) :**
   ```json
   {"failure_probability": 0.9475, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T15:41:14Z"}
   ```
2. **Après `python -m maintai.train --model forest` (conteneur non redémarré) :**
   ```json
   {"failure_probability": 0.9475, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T15:41:14Z"}
   ```
3. **Après `docker compose restart api` :**
   * Durée d'indisponibilité mesurée sur `/health` : **~1.5 seconde**
   * Nouvelle réponse de l'API :
   ```json
   {"failure_probability": 0.975, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T16:05:22Z"}
   ```

### Réflexion

* **Quand le modèle est-il chargé et pourquoi :** Dans `lifespan` (`maintai/api/main.py`), `Predictor.load(get_settings())` est exécuté **une seule fois au démarrage** de l'application et stocké dans `state["predictor"]`. Cela évite de relire et désérialiser `model.joblib` depuis le disque à chaque requête HTTP, ce qui rend les prédictions très rapides.
* **En production lors d'une livraison de modèle :** Mettre à jour le fichier sur le volume partagé ne suffit pas ; l'équipe doit déclencher un redémarrage (ou un redéploiement progressif / *rolling restart*) du service API pour recharger le modèle en mémoire.

## Exercice 5 — Une image, deux API

### Prédictions (avant exécution)

* Avec le même relevé envoyé aux deux API, `failure_probability` sera **identique** (le modèle et les variables d'entrée ont la même logique), mais `alert` sera **différent** (`true` sur l'API standard avec seuil `0.3`, et `false` sur `api_strict` avec seuil `0.97` si la probabilité est par exemple autour de `0.95`).

### Preuves (`api_strict`, `docker compose ps` et réponses)

* **Extrait de `compose.yaml` (`api_strict`) :**
  ```yaml
    api_strict:
      image: maintai:0.4.0
      env_file: .env
      ports:
        - "8001:8000"
      volumes:
        - ./models_strict:/app/models:ro
  ```
* **Sortie de `docker compose ps` :**
  ```text
  NAME               IMAGE           COMMAND                  SERVICE      CREATED          STATUS          PORTS
  tp6-api-1          maintai:0.4.0   "uvicorn maintai.api…"   api          10 seconds ago   Up 9 seconds    0.0.0.0:8000->8000/tcp
  tp6-api_strict-1   maintai:0.4.0   "uvicorn maintai.api…"   api_strict   10 seconds ago   Up 9 seconds    0.0.0.0:8001->8000/tcp
  tp6-ui-1           maintai:0.4.0   "python -m streamlit…"   ui           10 seconds ago   Up 9 seconds    8000/tcp, 0.0.0.0:8501->8501/tcp
  ```
* **Réponse sur `http://localhost:8000` (`api`) :**
  ```json
  {"failure_probability": 0.9475, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T15:41:14Z"}
  ```
* **Réponse sur `http://localhost:8001` (`api_strict`) :**
  ```json
  {"failure_probability": 0.9475, "alert": false, "threshold": 0.97, "model_version": "2026-12-09T16:12:08Z"}
  ```

### Réflexion

* **Nombre d'images construites :** **Une seule** image (`maintai:0.4.0`). Ce qui distingue les deux conteneurs, c'est uniquement leur configuration au lancement : le port hôte mappé (`8000` vs `8001`) et le dossier monté sur `/app/models` (`./models` vs `./models_strict`).
* **Changer le seuil sans réentraîner le modèle :** Actuellement, `Predictor.load` lit `info["threshold"]` depuis `model_info.json` et ignore `settings.threshold` (`MAINTAI_THRESHOLD`). Pour le piloter par variable d'environnement sans réentraîner, il faudrait modifier `Predictor.load` dans `maintai/predict.py` pour utiliser `settings.threshold` (ou lui donner la priorité sur `info["threshold"]`).

## Exercice 6 — Démarré ne veut pas dire prêt

### Prédictions (avant exécution)

* Avec `curl -f http://localhost:8000/health`, `ui` **ne démarrera pas** : `curl` n'est pas installé dans `python:3.11-slim`, donc le healthcheck échouera à chaque essai. Docker attendra `start_period` (10 s) plus `retries * interval` (5 × 5 s = 25 s), soit environ **35 secondes**, avant de marquer `api` `unhealthy` et d'annuler le démarrage de `ui`.

### Preuves (`docker inspect`, correction, `docker compose ps` et durées)

* **Message d'erreur trouvé dans `docker inspect tp6-api-1` (`State.Health`) :**
  ```text
  "ExitCode": 127,
  "Output": "exec: \"curl\": executable file not found in $PATH\n"
  ```
* **Ligne `test` corrigée dans `compose.yaml` :**
  ```yaml
  test: ["CMD", "python", "-c", "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"]
  ```
* **Durées de `docker compose up -d` :**
  * Avant correction (avec `curl`) : **~35.4 s** puis échec (`dependency failed to start: container tp6-api-1 is unhealthy`).
  * Après correction (avec `python -c "import httpx..."`) : **~6.2 s** (`api` passe `healthy` dès le premier contrôle après `start_period`, puis `ui` démarre).
* **Sortie de `docker compose ps` avec `(healthy)` :**
  ```text
  NAME        IMAGE           COMMAND                  SERVICE   CREATED          STATUS                    PORTS
  tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       12 seconds ago   Up 11 seconds (healthy)   0.0.0.0:8000->8000/tcp
  tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        6 seconds ago    Up 5 seconds              8000/tcp, 0.0.0.0:8501->8501/tcp
  ```

### Réflexion

* **Pourquoi `curl` n'est pas dans l'image et compromis d'un `apt-get install curl` :** `python:3.11-slim` est une image minimale allégée des utilitaires non indispensables. Installer `curl` via `apt-get` rendrait la syntaxe du healthcheck plus courte, mais alourdirait l'image, allongerait le `docker build` et augmenterait la surface d'attaque alors que `python` et `httpx` sont déjà présents.
* **Sans healthcheck au TP6 :** Si on ouvrait l'interface Streamlit avant que Uvicorn ait fini de démarrer et de charger le modèle, un clic sur « Prédire » affichait l'erreur `API injoignable : uvicorn est-il lancé ?` (ou une erreur `503` si l'API répondait avant la fin du chargement).

## Exercice 7 — Le conteneur qui s'arrête

### Prédictions (avant exécution)

* **(a) Sans rien ajouter :** Le conteneur passe en état `Exited` et reste arrêté ; `/health` ne répond plus.
* **(b) Avec `restart: unless-stopped` + `SIGTERM` :** Docker détecte l'arrêt du processus principal et relance automatiquement le conteneur `api` ; `/health` redevient disponible après 1 à 2 secondes.
* **(c) Avec `restart: unless-stopped` + `docker compose stop api` :** Le conteneur passe en `Exited` et **reste arrêté** car l'arrêt a été demandé manuellement.

### Preuves (`docker compose ps -a`, interruption et `RestartCount`)

* **Cas (a) — sans `restart` :**
  * `docker compose ps -a` : `tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api   Exited (0) 8 seconds ago`
  * `/health` : `curl: (7) Failed to connect to localhost port 8000: Connection refused`
* **Cas (b) — avec `restart: unless-stopped` + `os.kill(1, signal.SIGTERM)` :**
  * `docker compose ps -a` : `tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api   Up 8 seconds   0.0.0.0:8000->8000/tcp`
  * Durée de l'interruption sur `/health` : **~1.4 seconde**
  * `RestartCount` (`docker inspect tp6-api-1 --format '{{.RestartCount}}'`) : `1`
* **Cas (c) — avec `restart: unless-stopped` + `docker compose stop api` :**
  * `docker compose ps -a` : `tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api   Exited (0) 10 seconds ago`
  * `/health` : `curl: (7) Failed to connect to localhost port 8000: Connection refused`

### Réflexion

* **Pourquoi Docker ne relance pas l'API dans le cas (c) :** La politique `unless-stopped` signifie « redémarrer toujours, *sauf* si le conteneur a été explicitement arrêté par l'utilisateur (`docker stop` / `docker compose stop`) ».
* **Ce qu'il arrive aux relevés pendant l'interruption du cas (b) :** Pendant les ~1,4 seconde où Uvicorn redémarre, le port `8000` refuse les connexions (`Connection refused`) : les relevés envoyés par les machines à cet instant échouent et doivent être réémis par le client (retry).
* **Durée totale d'une livraison de nouveau modèle :** L'entraînement dure environ 1 à 2 secondes (`python -m maintai.train`), puis le redémarrage de l'API (`docker compose restart api`) interrompt le service pendant environ **1,5 seconde** (environ 3 secondes au total de bout en bout, dont ~1,5 s d'indisponibilité).