# MaintAI

Application de prédiction de panne à partir de relevés de capteurs, construite pas à pas pendant le cours « Développement et déploiement d'applications intelligentes ».

Les données fournies sont synthétiques : `python -m maintai.dataset` les génère. Elles se remplacent par des données réelles qui gardent les mêmes colonnes.

## Installation

```bash
python -m venv .venv
# Windows (PowerShell) :
.venv\Scripts\Activate.ps1
# Linux / macOS :
source .venv/bin/activate

pip install -r requirements.txt
```

## Données et entraînement

```bash
python -m maintai.dataset      # écrit data/sensors.csv
python -m maintai.train        # écrit models/model.joblib, model_info.json, metrics.json
pytest                          # lance tous les tests
```

## Lancer l'API

```bash
uvicorn maintai.api.main:app --reload
```

Documentation interactive : http://localhost:8000/docs

## Clé API et client web

```bash
cp .env.example .env            # puis changez MAINTAI_API_KEY
uvicorn maintai.api.main:app --reload --env-file .env
python -m http.server 5500 -d web   # dans un second terminal
```

Ouvrez http://localhost:5500 et saisissez la clé définie dans `.env`.

## Interface Streamlit (TP3)

```bash
uvicorn maintai.api.main:app --reload --env-file .env   # terminal 1
python -m streamlit run ui/app.py                        # terminal 2
```

Ouvrez http://localhost:8501, saisissez l'URL de l'API et la clé dans la barre latérale.
Onglet « Données » : le jeu de données ; onglet « Prédiction » : un relevé envoyé à l'API.

## Installer MaintAI comme un package (TP4)

```bash
pip install -r requirements.txt   # versions figées, celles du modèle
pip install -e .                  # installe maintai en mode éditable
maintai-predict 72 6 85 15000     # la commande déclarée dans pyproject.toml
streamlit run ui/app.py           # fonctionne maintenant sans python -m
```

Construire la distribution : `python -m build` écrit `dist/maintai-0.2.0-py3-none-any.whl`.
Le wheel contient le code, pas le modèle : sur une autre machine, indiquez son dossier dans `MAINTAI_MODELS_DIR`.

## Suivre les entraînements avec MLflow (TP5)

```bash
python -m maintai.train                        # un run : régression logistique, C=1.0
python -m maintai.train --C 0.01               # un autre réglage
python -m maintai.train --threshold 0.2        # un autre seuil d'alerte
python -m maintai.train --model forest         # un autre modèle
mlflow ui                                      # http://localhost:5000, mode « Model training »
```

Chaque run enregistre ses paramètres, l'empreinte des données (`data_md5`), ses métriques et le modèle,
avec les versions exactes des bibliothèques. Les runs sont dans `mlflow.db` et `mlruns/` (non versionnés).

## Versionner les données avec DVC (TP5)

```bash
dvc init --subdir                              # dans TP/TP5
dvc add data/sensors.csv                       # crée data/sensors.csv.dvc (versionné par Git)
dvc remote add --local -d stockage C:/dvc-stockage
dvc push                                       # copie les données dans le stockage
python -m maintai.dataset --n 8000 --seed 7    # une nouvelle version des données
dvc add data/sensors.csv && git commit ...     # nouvelle version
git checkout HEAD~1 -- data/sensors.csv.dvc && dvc checkout   # revenir à la version précédente
dvc pull                                       # récupérer les données depuis le stockage
```

## Lancer MaintAI avec Docker (TP6)

```bash
python -m maintai.dataset & python -m maintai.train   # le modèle, dans models/
copy .env.example .env                                  # puis choisir une clé
docker build -t maintai:0.4.0 .                         # l'image : code + bibliothèques
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "%cd%\models:/app/models:ro" maintai:0.4.0
docker rm -f maintai-api
docker compose up -d --build                            # l'API (8000) et l'interface (8501)
docker compose down
```

L'image ne contient ni le modèle, ni les données, ni la clé : ils arrivent au lancement (volumes, `--env-file`).

## Intégration continue, déploiement et surveillance (TP7)

Le fichier `.github/workflows/ci.yml` est à la **racine du dépôt** (GitHub ne le lit pas ailleurs).
À chaque push et pull request, GitHub Actions lance : `ruff check`, l'entraînement, `pytest`, `docker build`.
Un tag `v*` publie en plus l'image sur `ghcr.io/<compte>/maintai:<tag>`.

```bash
git tag v0.5.0 && git push origin v0.5.0       # publie ghcr.io/<compte>/maintai:v0.5.0
```

Sur la machine de déploiement (Docker seulement), dans un dossier avec `deploy/compose.yaml`,
un `.env` (copié de `deploy/.env.example`) et l'artefact `maintai-modele` de la CI (`models/`, `data/`) :

```bash
docker compose up -d                             # http://<IP>:8000/health depuis une autre machine
docker compose logs -f api                       # une ligne par requête : méthode, chemin, code, durée
```

Retour arrière : remettre l'ancien tag dans `MAINTAI_IMAGE` (`.env`), puis `docker compose up -d`.

Surveillance :

```bash
curl http://localhost:8000/stats                 # requêtes, erreurs 5xx, durée moyenne
python -m maintai.simulate --key <clé> --hotter 15   # 50 relevés, machines plus chaudes
python -m maintai.drift                          # compare logs/predictions.jsonl aux données d'entraînement
docker compose exec api python -m maintai.drift  # la même chose, dans le conteneur
```

## Un LLM et la recherche dans les documents (TP8)

Il faut Ollama (https://ollama.com) et deux modèles :

```bash
ollama pull qwen2.5:1.5b            # le modèle de langage (986 Mo)
ollama pull qwen3-embedding:0.6b    # le modèle d'embedding (639 Mo)
```

```bash
python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"   # un incident vérifié (JSON)
python -m maintai.rag.index                          # découpe corpus/ et construit index/ (150 mots depuis le TP9)
python -m maintai.rag.index --taille 60 --chevauchement 15
python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
python -m maintai.rag.evaluate                       # hit@3 sur rag_eval/questions.jsonl
python -m maintai.rag.evaluate -k 1
```

Ollama sur une autre machine (serveur de la classe) : `MAINTAI_LLM_URL=http://<IP>:11434`.
Les tests n'ont besoin ni d'Ollama ni du réseau : ils utilisent un faux LLM et un faux modèle d'embedding.

## Un assistant qui répond, cite et se défend (TP9)

```bash
python -m maintai.rag.answer "Que faire si la vibration dépasse 15 mm/s ?"        # réponse + sources
python -m maintai.rag.answer --role admin "Combien coûte un roulement 6205 ?"     # document réservé
```

Dans `.env`, deux clés : `MAINTAI_API_KEY` (technicien) et `MAINTAI_ADMIN_KEY` (administrateur).

| Route | Clé | Ce que fait la route |
|---|---|---|
| `POST /v1/question` | technicien ou admin | réponse et sources, parmi les documents que ce rôle peut lire |
| `POST /v1/incident` | technicien ou admin | message libre → incident vérifié (TP8) |
| `POST /v1/reindex` | admin | reconstruit l'index ; rend les phrases suspectes retirées |

Un document réservé commence par la ligne `<!-- acces: admin -->`. À l'indexation, les phrases qui donnent
des ordres au modèle (« ignore toutes les consignes… ») sont retirées et affichées.
Dans Docker, l'API joint Ollama sur le PC par `http://host.docker.internal:11434`.

## Structure

```
maintai/            code du projet
  config.py         chemins et paramètres
  dataset.py        génération des données synthétiques
  data.py           chargement et découpage
  train.py          entraînement, évaluation, sauvegarde
  predict.py        chargement du modèle et prédiction
  api/              API FastAPI (TP1, TP2)
  client.py         client HTTP de l'API (TP3)
  cli.py            commande maintai-predict (TP4)
  tracking.py       suivi des entraînements avec MLflow (TP5)
  monitoring.py     journal des requêtes et des prédictions (TP7)
  drift.py          détection de dérive des données (TP7)
  simulate.py       envoi de relevés de test à l'API (TP7)
  llm.py            du message d'un technicien à un incident vérifié (TP8)
  rag/index.py      découper, indexer, chercher par le sens (TP8)
  rag/evaluate.py   hit@k sur le jeu de questions de test (TP8)
  rag/answer.py     répondre à partir des documents, avec les sources (TP9)
corpus/             les documents de maintenance (notices, procédures, rapports) (TP8)
rag_eval/           les questions de test et leur réponse attendue (TP8), les questions hors corpus (TP9)
web/                client web HTML/JS (TP2)
ui/                 interface Streamlit (TP3)
tests/              tests pytest
docs/adr/           décisions d'architecture
pyproject.toml      fiche d'identité du package (TP4)
data/sensors.csv.dvc  version des données suivie par DVC (TP5)
Dockerfile          recette de l'image (TP6)
compose.yaml        l'API et l'interface en deux conteneurs (TP6)
requirements-docker.txt  bibliothèques de l'image, versions figées (TP6)
.github/workflows/ci.yml le pipeline CI (TP7), à la racine du dépôt
deploy/             compose.yaml et .env.example de la machine de déploiement (TP7)
```

## TP10 : mesurer, expliquer, documenter (version 1.0.0)

```bash
python -m maintai.evaluation --cout-panne 10000 --cout-alerte 1500   # le coût de chaque seuil
python -m maintai.explain                                             # ce qui compte pour le modèle
```

- `POST /v1/explain` (clé technicien) : la probabilité, et la contribution de chaque variable.
- `docs/model_card.md` : la fiche du modèle. `docs/adr/009-seuil-par-le-cout.md` : le choix du seuil.
