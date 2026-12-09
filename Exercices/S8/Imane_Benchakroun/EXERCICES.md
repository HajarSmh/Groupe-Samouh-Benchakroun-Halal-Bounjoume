# Exercices · Séance 8 : Docker et Docker Compose

**Auteur :** Imane Benchakroun  ·  **Groupe :** Samouh · Benchakroun · Halal · Bounjoume  ·  **Date :** 09/12/2026

> Toutes les sorties ci-dessous viennent de ma machine (dossier `Tps/Tp6/Benchakroun_Imane/TP6`).
> Les builds ont été lancés avec `--progress=plain` pour lire les étapes `CACHED`.
> Dans ce journal, `#6` à `#10` correspondent aux étapes `[2/6]` à `[6/6]` du Dockerfile
> (`#1` à `#5` sont les étapes internes de Docker et `[1/6] FROM`).

---

## Exercice 1 — Quatre Dockerfile en panne

### Les différences

| Fichier | La différence par rapport au bon Dockerfile |
|---|---|
| `Dockerfile_A` | `CMD [..., "--host", "127.0.0.1", ...]` au lieu de `0.0.0.0` |
| `Dockerfile_B` | la ligne `COPY ui ./ui` est supprimée |
| `Dockerfile_C` | `COPY maintai ./maintai_code` au lieu de `COPY maintai ./maintai` |
| `Dockerfile_D` | `COPY maintai` et `COPY ui` placés avant `RUN pip install` |

### Prédictions (avant exécution)

| Fichier | Build ? | Le conteneur reste lancé ? | `/health` répond ? | Test qui échoue |
|---|---|---|---|---|
| `Dockerfile_A` | oui | oui | non (127.0.0.1 = « ce conteneur seulement ») | `test_api_listens_on_all_interfaces` |
| `Dockerfile_B` | oui | oui pour l'API ; `ui` de Compose s'arrête | oui | aucun |
| `Dockerfile_C` | oui | non (uvicorn ne trouve pas `maintai`) | non | aucun |
| `Dockerfile_D` | oui (mais lent) | oui | oui | `test_dockerfile_installs_libraries_before_copying_the_code` |

### Preuves

| Fichier | `pytest tests/test_docker.py` | `docker ps -a` | Dernière ligne de `docker logs exo` | `/health` (port 8002) |
|---|---|---|---|---|
| `Dockerfile_A` | `1 failed, 5 passed` (`test_api_listens_on_all_interfaces`) | `Up 21 seconds` | `Uvicorn running on http://127.0.0.1:8000` | pas de réponse (curl : code 52, réponse vide) |
| `Dockerfile_B` | `6 passed` | `Up 20 seconds` | `Uvicorn running on http://0.0.0.0:8000` | `{"status":"ok","model_loaded":true}` |
| `Dockerfile_C` | `6 passed` | `Exited (1) 19 seconds ago` | `ModuleNotFoundError: No module named 'maintai'` | pas de réponse (curl : code 7, connexion impossible) |
| `Dockerfile_D` | `1 failed, 5 passed` (`test_dockerfile_installs_libraries_before_copying_the_code`) | `Up 21 seconds` | `Uvicorn running on http://0.0.0.0:8000` | `{"status":"ok","model_loaded":true}` |

Durées de build : A 5,3 s · B 2,8 s · C 2,2 s · **D 170,9 s** (seule copie qui réinstalle les bibliothèques).

**Copie B avec Docker Compose :**

```
NAME        IMAGE           COMMAND                  SERVICE   STATUS                      PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       Up 21 seconds               0.0.0.0:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        Exited (2) 18 seconds ago
```

```
ui-1  | Error: Invalid value: File does not exist: ui/app.py
```

### Réflexion

- **Les deux erreurs qui laissent tous les tests verts : B et C.** `test_docker.py` lit le texte
  du Dockerfile sans lancer Docker : il vérifie le `FROM`, que `pip install` vient avant
  `COPY maintai`, et que le `CMD` contient `0.0.0.0` et `8000`. Il ne vérifie ni que `ui/` est
  copié (B), ni le dossier de destination de `COPY maintai` (C). Ces deux erreurs ne se voient
  qu'à l'exécution : C au démarrage du conteneur (`Exited (1)`), B seulement au lancement du
  service `ui` par Compose (l'API, elle, marche).
- **L'erreur qui ne casse rien aujourd'hui mais fait perdre du temps : D.** L'API fonctionne,
  mais comme le code est copié avant `pip install`, chaque modification du code invalide le
  cache et réinstalle toutes les bibliothèques (170,9 s au lieu de quelques secondes ; voir
  aussi l'exercice 2). Ici, un test la détecte quand même.
- A est la seule erreur qui laisse le conteneur lancé et les logs « normaux », mais rend l'API
  injoignable depuis le PC : c'est le piège 2 du TP6.

## Exercice 2 — Le cache, chronométré

### Prédictions (avant exécution)

1. `# exercice 2` dans `maintai/predict.py` : Docker reprend à `[5/6] COPY maintai`. Quelques secondes.
2. `# exercice 2` dans `requirements-docker.txt` : Docker reprend à `[3/6] COPY requirements-docker.txt`
   et refait `pip install`. Plusieurs minutes.
3. `Dockerfile_D` puis modification de `predict.py` : Docker reprend à `COPY maintai`, qui est
   avant `pip install` : tout se réinstalle à chaque fois. Plusieurs minutes.

### Preuves

| Cas | Durée | Étapes `CACHED` |
|---|---|---|
| Référence (bon Dockerfile, rien modifié) | 5,0 s | `[2/6]` à `[6/6]` (tout) |
| 1. `# exercice 2` dans `maintai/predict.py` | **5,8 s** | `[2/6] WORKDIR`, `[3/6] COPY requirements-docker.txt`, `[4/6] RUN pip install` |
| 2. `# exercice 2` dans `requirements-docker.txt` | **181,5 s** | `[2/6] WORKDIR` seulement |
| 3a. `Dockerfile_D`, premier build | 241,6 s | `[2/6] WORKDIR` seulement |
| 3b. `Dockerfile_D`, après modification de `predict.py` | **214,8 s** | `[2/6] WORKDIR`, `[3/6] COPY requirements-docker.txt` |

(Avec `Dockerfile_D`, l'ordre est : `[2/6] WORKDIR`, `[3/6] COPY requirements-docker.txt`,
`[4/6] COPY maintai`, `[5/6] COPY ui`, `[6/6] RUN pip install`.)

**Écart observé.** Après `git restore`, le second build de référence n'était plus entièrement
en cache (`[5/6]` et `[6/6]` refaits), et le cas 3a a aussi refait `COPY requirements-docker.txt`.
Git avait prévenu (`LF will be replaced by CRLF`) : en restaurant les fichiers, il les a réécrits
avec les fins de ligne Windows. Le sens est identique, mais les octets ont changé, donc Docker
considère que le fichier a changé.

### Réflexion

- **Un simple commentaire réinstalle tout (cas 2)** : Docker ne comprend pas le fichier, il
  compare son **contenu** (une empreinte des octets). Un octet différent dans
  `requirements-docker.txt` change la couche `[3/6]`, et toutes les couches suivantes
  (`pip install`, le code) sont refaites. L'écart dû aux fins de ligne le confirme : même un
  changement invisible suffit.
- **Pourquoi copier les bibliothèques avant le code** : avec le bon ordre, modifier le code
  coûte 5,8 s ; avec `Dockerfile_D`, la même modification coûte 214,8 s, car `pip install`
  vient après le code et repart de zéro. Le code change à chaque séance, les bibliothèques
  rarement : on place l'étape lente et stable en premier pour qu'elle reste en cache.

## Exercice 3 — La clé dans l'image ?

### Prédictions (avant exécution)

| Cas | Les fichiers | `.env` dans l'image ? |
|---|---|---|
| 1 | `COPY . .` ; `.dockerignore` d'origine | non (`.dockerignore` le bloque) |
| 2 | `COPY . .` ; la ligne `.env` retirée de `.dockerignore` | **oui** |
| 3 | les deux `COPY` d'origine ; la ligne `.env` retirée de `.dockerignore` | non (on ne copie que `maintai/` et `ui/`) |

### Preuves

**Cas 1** · `ls -A /app` :

```
.dockerignore  .env.example  .gitignore  COMPTE_RENDU.md  Dockerfile  README.md  compose.yaml
docs  exos_1_3.ps1  exos_1_3_log.txt  maintai  pyproject.toml  pytest.ini  releve.json
releve_ok.json  requirements-docker.txt  requirements.txt  ui  variantes  web
```

`cat /app/.env` : `cat: /app/.env: No such file or directory`

**Cas 2** · `ls -A /app` : la même liste, **avec `.env`**.

`cat /app/.env` :

```
# Copiez ce fichier en .env et changez les valeurs. Ne commitez jamais .env.
MAINTAI_API_KEY=***        (la vraie clé s'affichait ici ; masquée dans ce fichier)
MAINTAI_CORS_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

**Cas 3** · `ls -A /app` :

```
maintai  requirements-docker.txt  ui
```

`cat /app/.env` : `cat: /app/.env: No such file or directory`

### Réflexion

- **La clé fuit seulement dans le cas 2.** Il fallait deux erreurs à la fois : un `COPY . .`
  trop large **et** `.env` absent du `.dockerignore`. Chaque protection suffit seule : des
  `COPY` précis (cas 3) ou le `.dockerignore` (cas 1).
- Le cas 1 montre aussi le défaut de `COPY . .` : même sans la clé, l'image contient des
  fichiers inutiles (compte rendu, scripts d'essai, `variantes/`, `releve_ok.json`...), et
  n'importe quelle modification de ces fichiers invalide le cache.
- **Si l'image du cas 2 était publiée sur un registre public**, n'importe qui pourrait faire
  `docker pull` puis lire `/app/.env`. Supprimer l'image ne suffit pas : elle a pu être
  téléchargée entre-temps, et elle reste dans les caches. Il faut **considérer la clé comme
  compromise et la changer** (nouvelle `MAINTAI_API_KEY` dans `.env`, redémarrer l'API), puis
  corriger le Dockerfile et le `.dockerignore`.

---

## Exercice 4 — Le modèle change, le conteneur non

Relevé utilisé : `{"temperature_c": 72, "vibration_mm_s": 6, "load_pct": 85, "runtime_hours": 15000}`.

### Prédictions (avant exécution)

- Juste après l'entraînement de la forêt, le conteneur toujours lancé : `model_version` **ne change
  pas**. Le fichier `models/model.joblib` change bien (le volume le montre au conteneur), mais
  l'API a déjà le modèle en mémoire.
- Après `docker compose restart api` : `model_version` **change**, l'API relit le modèle au démarrage.

### Preuves

| Étape | Réponse de l'API |
|---|---|
| 1. Modèle d'origine | `{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T18:38:38Z"}` |
| 2. Après `python -m maintai.train --model forest`, sans redémarrer | `{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T18:38:38Z"}` |
| 3. Après `docker compose restart api` | `{"failure_probability":0.9,"alert":true,"threshold":0.3,"model_version":"2026-12-09T20:27:48Z"}` |
| 4. Modèle d'origine remis (`python -m maintai.train`, puis restart) | `{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T20:28:26Z"}` |

**Durée de l'interruption** : `/health` ne répond de nouveau qu'**après 7,4 s**, mesurées depuis
le lancement de `docker compose restart api` (la commande elle-même dure environ 2,7 s, puis
l'API met encore 4,7 s à redémarrer et à charger le modèle).

### Réflexion

- **Quand le modèle est-il chargé ?** Dans `lifespan` (`maintai/api/main.py`) :

  ```python
  async def lifespan(app: FastAPI):
      # Le modèle est chargé une seule fois, au démarrage, et non à chaque requête
      try:
          state["predictor"] = Predictor.load(get_settings())
      except FileNotFoundError:
          state["predictor"] = None  # l'API démarre quand même ; /health le signale
      yield
      state.clear()
  ```

  Le modèle est lu **une seule fois, au démarrage**, et gardé en mémoire. C'est pour cela que
  l'étape 2 renvoie encore l'ancien modèle.
- **Pourquoi c'est un bon choix pour la vitesse** : relire et désérialiser `model.joblib` à
  chaque requête coûterait un accès disque à chaque prédiction. En mémoire, la réponse est immédiate.
- **En production, à chaque nouveau modèle**, l'équipe doit : déposer le nouveau modèle dans le
  dossier monté (`models/`), puis **redémarrer l'API** pour qu'elle le charge, et vérifier
  `model_version` (et `/health`). Le redémarrage coupe l'API quelques secondes (7,4 s ici) ;
  pour l'éviter, il faudrait plusieurs instances redémarrées l'une après l'autre.

## Exercice 5 — Une image, deux API

### Prédictions (avant exécution)

La **probabilité sera la même** (même modèle, même code, même relevé : seuil mis à part, les deux
modèles sont entraînés de la même façon sur les mêmes données). **L'alerte sera différente** :
0,9475 ≥ 0,3 donne `true` sur l'API normale, mais 0,9475 < 0,97 donne `false` sur `api_strict`.

### Preuves

Second modèle :

```
set MAINTAI_MODELS_DIR=models_strict      (PowerShell : $env:MAINTAI_MODELS_DIR = "models_strict")
python -m maintai.train --threshold 0.97
→ Modèle sauvegardé dans models_strict\model.joblib
```

Service ajouté dans `compose.yaml` :

```yaml
  api_strict:
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8001:8000"
    volumes:
      - ./models_strict:/app/models:ro
```

`docker compose ps` :

```
NAME               IMAGE           COMMAND                  SERVICE      STATUS         PORTS
tp6-api-1          maintai:0.4.0   "uvicorn maintai.api…"   api          Up 7 seconds   0.0.0.0:8000->8000/tcp
tp6-api_strict-1   maintai:0.4.0   "uvicorn maintai.api…"   api_strict   Up 7 seconds   0.0.0.0:8001->8000/tcp
tp6-ui-1           maintai:0.4.0   "python -m streamlit…"   ui           Up 6 seconds   0.0.0.0:8501->8501/tcp
```

| API | Réponse |
|---|---|
| `http://localhost:8000` (`api`) | `{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T20:28:26Z"}` |
| `http://localhost:8001` (`api_strict`) | `{"failure_probability":0.9475,"alert":false,"threshold":0.97,"model_version":"2026-12-09T20:29:04Z"}` |

### Réflexion

- **Nombre d'images construites : aucune nouvelle.** Les deux API tournent avec la même image
  `maintai:0.4.0`.
- **Ce qui distingue les deux conteneurs** : seulement leur configuration au lancement, le port
  publié (8000 ou 8001) et le dossier monté sur `/app/models` (`models` ou `models_strict`), donc
  le modèle et son `model_info.json` (`"threshold": 0.97`).
- **Changer le seuil sans réentraîner** : aujourd'hui le seuil vient du modèle,
  `maintai/predict.py` ligne 26 : `threshold=info["threshold"]`. La variable `MAINTAI_THRESHOLD`
  est bien lue dans `maintai/config.py` (ligne 40 : `threshold=float(os.getenv("MAINTAI_THRESHOLD", "0.3"))`),
  mais `Predictor.load` ne l'utilise pas. Il faudrait modifier `Predictor.load` pour prendre
  `settings.threshold` quand `MAINTAI_THRESHOLD` est définie, puis donner la valeur dans
  `compose.yaml` (`environment: MAINTAI_THRESHOLD: "0.97"`) : même modèle, même image, deux seuils.

## Exercice 6 — Démarré ne veut pas dire prêt

### Prédictions (avant exécution)

`curl` ne fait sans doute pas partie d'une image `slim` : le healthcheck échouera à chaque essai.
L'interface **ne démarrera pas** : Docker attend `start_period` (10 s) puis `retries` × `interval`
(5 × 5 s = 25 s), soit environ **35 s**, avant de déclarer `api` `unhealthy` ; `ui` reste alors
non démarrée.

### Preuves

**Avec `curl`** : `docker compose up -d` rend la main après **33,3 s** :

```
 Container tp6-api-1  Waiting
 Container tp6-api-1  Error
dependency failed to start: container tp6-api-1 is unhealthy
```

```
NAME        IMAGE           SERVICE   STATUS                      PORTS
tp6-api-1   maintai:0.4.0   api       Up 31 seconds (unhealthy)   0.0.0.0:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   ui        Created
```

Cause trouvée avec `docker inspect tp6-api-1` (`State.Health`), répétée à chaque essai :

```
"unhealthy" -1 OCI runtime exec failed: exec failed: unable to start container process:
exec: "curl": executable file not found in $PATH
```

**Ligne `test` corrigée** (Python et `httpx` sont dans l'image) :

```yaml
      test: ["CMD", "python", "-c", "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"]
```

**Après correction** : `docker compose up -d` rend la main après **8,4 s** :

```
 Container tp6-api-1  Waiting
 Container tp6-api-1  Healthy
 Container tp6-ui-1  Starting
 Container tp6-ui-1  Started
```

```
NAME        IMAGE           SERVICE   STATUS                   PORTS
tp6-api-1   maintai:0.4.0   api       Up 6 seconds (healthy)   0.0.0.0:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   ui        Up Less than a second    0.0.0.0:8501->8501/tcp
```

L'API est déclarée `healthy` dès le premier essai réussi, et `ui` ne démarre qu'à ce moment-là.

### Réflexion

- **Pourquoi `curl` n'est pas dans l'image** : `python:3.11-slim` est une image réduite au
  minimum ; elle contient Python, pas les outils système comme `curl`. Le Dockerfile n'ajoute que
  les bibliothèques Python de `requirements-docker.txt`.
- **Installer `curl` dans le Dockerfile** (`RUN apt-get update && apt-get install -y curl`) :
  on y gagne un healthcheck court et classique. On y perd : une image plus lourde, un build plus
  long, une couche de plus, et un programme de plus à maintenir et à sécuriser. Python et `httpx`
  sont déjà là : les réutiliser ne coûte rien.
- **Dans le TP6 sans healthcheck**, `depends_on` lançait `ui` dès que le conteneur `api` était
  démarré, pas quand l'API répondait. Si on cliquait sur « Prédire » avant qu'uvicorn soit prêt
  (environ 5 à 15 s ici), l'interface affichait « API injoignable : uvicorn est-il lancé ? ».

## Exercice 7 — Le conteneur qui s'arrête

### Prédictions (avant exécution)

- **(a) sans rien ajouter** : uvicorn s'arrête, le conteneur passe en `Exited` et y reste ;
  `/health` ne répond plus.
- **(b) avec `restart: unless-stopped`** : Docker voit que le processus principal s'est arrêté et
  relance le conteneur ; `/health` revient après quelques secondes.
- **(c) avec `restart: unless-stopped`, arrêté par `docker compose stop api`** : le conteneur
  reste `Exited`, car l'arrêt a été demandé volontairement.

### Preuves

| Cas | Ligne `api` de `docker compose ps -a` (10 s après l'arrêt) | `/health` |
|---|---|---|
| (a) sans `restart` | `tp6-api-1 ... Exited (0) 9 seconds ago` | pas de réponse (curl : code 7, connexion refusée) |
| (b) `restart: unless-stopped` + SIGTERM | `tp6-api-1 ... Up 13 seconds  0.0.0.0:8000->8000/tcp` | `{"status":"ok","model_loaded":true}` |
| (c) `restart: unless-stopped` + `docker compose stop api` | `tp6-api-1 ... Exited (0) 10 seconds ago` | pas de réponse (curl : code 7) |

Cas (b) : **durée de l'interruption : 4,8 s** (de l'arrêt d'uvicorn au retour de `/health`),
**`RestartCount` : 1**.

### Réflexion

- **Pourquoi Docker ne relance pas l'API dans le cas (c)** : `unless-stopped` veut dire
  « relancer toujours, **sauf** si quelqu'un a arrêté le conteneur volontairement »
  (`docker stop`, `docker compose stop`). Dans le cas (b), uvicorn s'est arrêté seul, comme dans
  une panne : Docker le relance.
- **Pendant l'interruption du cas (b)**, le port 8000 refuse les connexions : les relevés
  envoyés par les machines pendant ces 4,8 s échouent. Ils sont perdus, sauf si le client
  réessaie (retry) ou les garde en file d'attente.
- **Durée d'une livraison de nouveau modèle**, avec mes mesures : l'entraînement (quelques
  secondes ici), puis le redémarrage de l'API, qui la coupe entre **4,8 s** (exercice 7) et
  **7,4 s** (exercice 4, mesuré depuis le lancement de `docker compose restart`). Chaque
  livraison coûte donc environ 5 à 7 s d'indisponibilité ; pour l'éviter, il faudrait au moins
  deux instances de l'API, redémarrées l'une après l'autre.
