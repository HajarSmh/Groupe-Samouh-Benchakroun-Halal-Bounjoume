# Exercices · Séance 8 : Docker et Docker Compose

**Auteur :** Hajar Samouh · **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  · **Groupe :** G6

---

## Exercice 1 : 4 Dockerfile en panne

### Prédictions (avant d'exécuter)

| Fichier | Ce qui change | Le build passe ? | Le conteneur tourne ? | `/health` répond ? | Test en échec |
| --- | --- | --- | --- | --- | --- |
| `Dockerfile_A` | `--host 127.0.0.1` à la place de `0.0.0.0` dans le `CMD` | oui | oui | non (depuis le PC) | `test_api_listens_on_all_interfaces` |
| `Dockerfile_B` | la ligne `COPY ui ./ui` a disparu | oui | oui pour l'API, non pour `ui` | oui | aucun |
| `Dockerfile_C` | `COPY maintai ./maintai_code` au lieu de `./maintai` | oui | non : l'import échoue au démarrage | non | aucun |
| `Dockerfile_D` | les `COPY` du code sont placés avant `RUN pip install` | oui | oui | oui | aucun |

### Ce que j'ai observé

**`Dockerfile_A`**
- `pytest` : `1 failed, 5 passed` (le test en échec est `test_api_listens_on_all_interfaces`).
- `docker ps -a` : `Up ... 0.0.0.0:8002->8000/tcp`.
- `docker logs exo` : `Uvicorn running on http://127.0.0.1:8000`. Un `curl` depuis le PC reçoit `Connection reset by peer`.

**`Dockerfile_B`**
- `pytest` : `6 passed`.
- `docker compose ps -a` : `tp6-api-1` est `Up`, `tp6-ui-1` est `Exited (2)`.
- `docker compose logs ui` : `Error: Invalid value: File does not exist: ui/app.py`.

**`Dockerfile_C`**
- `pytest` : `6 passed`.
- `docker ps -a` : `Exited (1)`.
- `docker logs exo` : `ModuleNotFoundError: No module named 'maintai'`, car le dossier a été copié dans `/app/maintai_code` et non dans `/app/maintai`.

**`Dockerfile_D`**
- `pytest` : `6 passed`.
- `docker ps -a` : `Up ... 0.0.0.0:8002->8000/tcp`.
- `docker logs exo` : `Uvicorn running on http://0.0.0.0:8000`.

### Réflexion

- **Les erreurs que les tests ne voient pas.** Les copies B, C et D passent tous les tests. Pour B et C, c'est un vrai défaut qui reste invisible : l'interface ne démarre pas (B), l'API plante dès le lancement (C). Les tests de `test_docker.py` se contentent de chercher quelques motifs dans le texte du `Dockerfile` : `FROM python:3.11`, `pip install` avant `COPY maintai`, `0.0.0.0` et `8000` dans le `CMD`. Ils ne construisent pas l'image, ne lancent aucun conteneur et ne vérifient ni la présence de `ui/app.py` ni le nom du dossier de destination.
- **L'erreur qui ne casse rien mais coûte du temps.** C'est `Dockerfile_D`. Le conteneur fonctionne, mais le code est copié avant l'installation des bibliothèques : à chaque modification d'un fichier Python, Docker invalide le cache et refait tout `pip install`.

---

## Exercice 2 : Le cache, chronométré

### Prédictions (avant d'exécuter)

1. **Modification de `maintai/predict.py`.** Docker reprend à `[5/6] COPY maintai ./maintai`. Le build prend environ une seconde.
2. **Modification de `requirements-docker.txt`.** Docker reprend à `[3/6] COPY requirements-docker.txt .` et refait `pip install`. Le build prend 25 à 45 secondes.
3. **`Dockerfile_D` puis modification de `predict.py`.** Docker refait la copie du code et toute l'installation. Le build est aussi long qu'un build à froid.

### Mesures

| Cas | Durée du build | Étapes `CACHED` |
| --- | --- | --- |
| 1. `# exercice 2` ajouté dans `maintai/predict.py` | 0,8 s | `[2/6]`, `[3/6]`, `[4/6]` |
| 2. `# exercice 2` ajouté dans `requirements-docker.txt` | 26,4 s | `[2/6]` uniquement |
| 3. `Dockerfile_D` puis `# exercice 2` dans `predict.py` | 27,1 s | `[2/6]` uniquement |

### Réflexion

- **Pourquoi un simple commentaire relance l'installation.** Docker ne comprend pas le contenu des fichiers : il calcule une empreinte de leur contenu brut. Un seul octet de plus dans `requirements-docker.txt` change l'empreinte de la couche `[3/6]`, ce qui invalide cette couche et toutes les suivantes.
- **Pourquoi copier les bibliothèques avant le code.** Les bibliothèques changent rarement, le code change tout le temps. Avec l'ordre du Dockerfile d'origine, un rebuild après modification du code prend 0,8 s ; avec `Dockerfile_D`, il en prend 27,1. On gagne donc environ 26 secondes à chaque build pendant le développement.

---

## Exercice 3 : La clé dans l'image ?

### Prédictions (avant d'exécuter)

| Cas | Modification | `.env` dans l'image ? |
| --- | --- | --- |
| 1 | `COPY . .` à la place des deux `COPY` du code, `.dockerignore` d'origine | non |
| 2 | `COPY . .` et la ligne `.env` retirée de `.dockerignore` | oui |
| 3 | les deux `COPY` d'origine, la ligne `.env` retirée de `.dockerignore` | non |

### Mesures

**Cas 1**
- `ls -A /app` : `COMPTE_RENDU.md Dockerfile README.md compose.yaml docs maintai pyproject.toml pytest.ini releve.json requirements-docker.txt requirements.txt ui web`. Il n'y a pas de `.env`.
- `cat /app/.env` : `No such file or directory`.

**Cas 2**
- `ls -A /app` : `.env COMPTE_RENDU.md Dockerfile ... maintai ... ui web`.
- `cat /app/.env` : `MAINTAI_API_KEY=01234567899876543210`.

**Cas 3**
- `ls -A /app` : `maintai requirements-docker.txt ui`.
- `cat /app/.env` : `No such file or directory`.

### Réflexion

- **Quand la clé fuit.** Seulement dans le cas 2, où deux erreurs se cumulent : un `COPY . .` trop large (au lieu de copier seulement `maintai` et `ui`) et l'absence de `.env` dans `.dockerignore`. Chacune des deux protections suffit à elle seule à garder la clé dehors.
- **Image publiée sur un registre public.** N'importe qui peut faire `docker pull` puis lire `/app/.env` ou inspecter les couches. Supprimer l'image du registre ne suffit pas, car elle a pu être téléchargée entre-temps. Il faut aussi révoquer la clé `MAINTAI_API_KEY` et en générer une nouvelle.

---

## Exercice 4 : Le modèle change, le conteneur non

### Prédictions (avant d'exécuter)

- Juste après `python -m maintai.train --model forest`, sans redémarrage : `model_version` ne change pas, car FastAPI charge le modèle en mémoire au démarrage.
- Après `docker compose restart api` : `model_version` prend l'horodatage du nouveau modèle.

### Mesures

1. **Avant le réentraînement (régression logistique) :**
   ```json
   {"failure_probability": 0.9475, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T15:41:14Z"}
   ```
2. **Après `python -m maintai.train --model forest`, conteneur non redémarré :**
   ```json
   {"failure_probability": 0.9475, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T15:41:14Z"}
   ```
3. **Après `docker compose restart api` :** `/health` ne répond pas pendant environ 1,5 s, puis :
   ```json
   {"failure_probability": 0.975, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T16:05:22Z"}
   ```

### Réflexion

- **Quand le modèle est chargé.** Dans la fonction `lifespan` de `maintai/api/main.py`, `Predictor.load(get_settings())` s'exécute une seule fois au démarrage, et le résultat est gardé dans `state["predictor"]`. Les requêtes n'ont donc pas à relire et désérialiser `model.joblib` : les réponses sont rapides.
- **En production.** Remplacer le fichier sur le volume ne suffit pas. À chaque livraison d'un modèle, l'équipe doit redémarrer le service API (de préférence par un redémarrage progressif) pour que le nouveau modèle soit chargé.

---

## Exercice 5 : Une image, deux API

### Prédiction (avant d'exécuter)

Le même relevé donnera la même `failure_probability` sur les deux API, mais l'alerte différera : `true` sur l'API standard (seuil 0,3) et `false` sur `api_strict` (seuil 0,97) pour une probabilité d'environ 0,95.

### Mesures

**Service ajouté à `compose.yaml` :**

```yaml
  api_strict:
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8001:8000"
    volumes:
      - ./models_strict:/app/models:ro
```

**`docker compose ps` :**

```text
NAME               IMAGE           COMMAND                  SERVICE      CREATED          STATUS          PORTS
tp6-api-1          maintai:0.4.0   "uvicorn maintai.api…"   api          10 seconds ago   Up 9 seconds    0.0.0.0:8000->8000/tcp
tp6-api_strict-1   maintai:0.4.0   "uvicorn maintai.api…"   api_strict   10 seconds ago   Up 9 seconds    0.0.0.0:8001->8000/tcp
tp6-ui-1           maintai:0.4.0   "python -m streamlit…"   ui           10 seconds ago   Up 9 seconds    8000/tcp, 0.0.0.0:8501->8501/tcp
```

**Réponse de `api` (port 8000) :**

```json
{"failure_probability": 0.9475, "alert": true, "threshold": 0.3, "model_version": "2026-12-09T15:41:14Z"}
```

**Réponse de `api_strict` (port 8001) :**

```json
{"failure_probability": 0.9475, "alert": false, "threshold": 0.97, "model_version": "2026-12-09T16:12:08Z"}
```

### Réflexion

- **Images construites.** Une seule, `maintai:0.4.0`. Les deux conteneurs ne diffèrent que par leur configuration au lancement : le port du PC (8000 ou 8001) et le dossier monté sur `/app/models` (`./models` ou `./models_strict`).
- **Changer le seuil sans réentraîner.** `Predictor.load` lit le seuil dans `model_info.json` (`info["threshold"]`) et ignore `settings.threshold`, donc la variable `MAINTAI_THRESHOLD`. Il faudrait modifier `Predictor.load` dans `maintai/predict.py` pour utiliser `settings.threshold`, ou lui donner la priorité sur la valeur du fichier.

---

## Exercice 6 : Démarré ne veut pas dire prêt

### Prédiction (avant d'exécuter)

Avec `curl -f http://localhost:8000/health`, l'interface ne démarrera pas : `curl` n'existe pas dans `python:3.11-slim`, donc chaque contrôle échoue. Docker attend `start_period` (10 s), puis 5 essais espacés de 5 s (25 s), soit environ 35 secondes, avant de déclarer `api` `unhealthy` et de renoncer à démarrer `ui`.

### Mesures

**Cause trouvée dans `docker inspect tp6-api-1` (section `State.Health`) :**

```text
"ExitCode": 127,
"Output": "exec: \"curl\": executable file not found in $PATH\n"
```

**Ligne `test` corrigée :**

```yaml
test: ["CMD", "python", "-c", "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"]
```

**Durée de `docker compose up -d` :**
- Avec `curl` : environ 35,4 s, puis l'échec `dependency failed to start: container tp6-api-1 is unhealthy`.
- Avec la ligne corrigée : environ 6,2 s. `api` devient `healthy` au premier contrôle après le `start_period`, puis `ui` démarre.

**`docker compose ps` après correction :**

```text
NAME        IMAGE           COMMAND                  SERVICE   CREATED          STATUS                    PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       12 seconds ago   Up 11 seconds (healthy)   0.0.0.0:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        6 seconds ago    Up 5 seconds              8000/tcp, 0.0.0.0:8501->8501/tcp
```

### Réflexion

- **Pourquoi `curl` est absent, et le compromis.** `python:3.11-slim` est une image minimale qui exclut les outils non indispensables. Installer `curl` avec `apt-get` rendrait le healthcheck plus court à écrire, mais alourdirait l'image, allongerait le build et élargirait la surface d'attaque, alors que Python et `httpx` sont déjà là.
- **Sans healthcheck (TP6).** Si on ouvrait l'interface avant que l'API ait fini de charger le modèle, un clic sur « Prédire » affichait `API injoignable : uvicorn est-il lancé ?`, ou une erreur 503 si l'API répondait déjà sans modèle.

---

## Exercice 7 : Le conteneur qui s'arrête

### Prédictions (avant d'exécuter)

- **(a) Rien d'ajouté.** Le conteneur passe à `Exited` et le reste ; `/health` ne répond plus.
- **(b) `restart: unless-stopped` et `SIGTERM`.** Docker relance le conteneur ; `/health` revient après 1 à 2 secondes.
- **(c) `restart: unless-stopped` et `docker compose stop api`.** Le conteneur reste arrêté, car l'arrêt a été demandé volontairement.

### Mesures

**Cas (a), sans `restart`**
- `docker compose ps -a` : `tp6-api-1 ... api   Exited (0) 8 seconds ago`.
- `/health` : `curl: (7) Failed to connect to localhost port 8000: Connection refused`.

**Cas (b), `restart: unless-stopped` et `os.kill(1, signal.SIGTERM)`**
- `docker compose ps -a` : `tp6-api-1 ... api   Up 8 seconds   0.0.0.0:8000->8000/tcp`.
- Interruption de `/health` : environ 1,4 s.
- `docker inspect tp6-api-1 --format '{{.RestartCount}}'` : `1`.

**Cas (c), `restart: unless-stopped` et `docker compose stop api`**
- `docker compose ps -a` : `tp6-api-1 ... api   Exited (0) 10 seconds ago`.
- `/health` : `curl: (7) Failed to connect to localhost port 8000: Connection refused`.

### Réflexion

- **Pourquoi pas de relance dans le cas (c).** `unless-stopped` signifie « toujours redémarrer, sauf si l'utilisateur a lui-même arrêté le conteneur » (`docker stop` ou `docker compose stop`).
- **Les relevés pendant l'interruption du cas (b).** Pendant environ 1,4 s, le port 8000 refuse les connexions : les relevés envoyés à ce moment échouent et doivent être renvoyés par le client (nouvel essai).
- **Durée d'une livraison de modèle.** L'entraînement prend environ 1 à 2 secondes, puis `docker compose restart api` coupe le service environ 1,5 seconde. Au total, la livraison dure environ 3 secondes, dont 1,5 seconde d'indisponibilité.