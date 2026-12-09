# ADR 005 : Conteneurisation de MaintAI et séparation code / modèle / secrets

Date : 09/12/2026 · Auteurs : Oussama Bounjoume (et membres du groupe)

## Contexte
MaintAI doit pouvoir s'exécuter de manière reproductible sur un serveur ou une machine distante sans préparer manuellement un environnement Python local ni copier des secrets dans l'image. Les données, les modèles entraînés et la clé API évoluent ou restent sensibles indépendamment du code applicatif.

## Options étudiées
1. **Embarquer le modèle (`models/`), les données (`data/`) et la clé API dans l'image Docker** :
   - *Avantages :* conteneur autonome dès le démarrage sans montage de volume ni `--env-file`.
   - *Inconvénients :* image plus lourde, obligation de reconstruire l'image à chaque ré-entraînement ou changement de données, et risque critique d'exposer des secrets (`MAINTAI_API_KEY`) si l'image ou le registre est partagé.
2. **Garder le code et les bibliothèques figées dans l'image (`maintai:0.4.0`), exclure les artefacts/secrets via `.dockerignore`, et fournir `models/`, `data/` et `.env` au lancement (volumes et `env_file`)** :
   - *Avantages :* image réutilisable et légère (sans `mlflow`, `dvc`, `pytest` ni `build`), mise à jour du modèle ou des données sans reconstruire l'image, et secrets injectés au runtime via `.env`.
   - *Inconvénients :* nécessite de monter les volumes (`./models:/app/models:ro`, `./data:/app/data:ro`) et de passer `.env` (`--env-file` ou `env_file`) lors du lancement.

## Décision
Nous conservons dans l'image `maintai:0.4.0` uniquement le code (`maintai/`, `ui/`) et les dépendances d'exécution figées (`requirements-docker.txt`), nous excluons `.venv/`, `data/`, `models/`, `.env`, `mlflow.db`, `mlruns/`, `.dvc/`, `tests/` et `.git/` dans `.dockerignore`, et nous montons `./models:/app/models:ro` ainsi que `./data:/app/data:ro` tout en passant `.env` au lancement (`--env-file .env` / `env_file: .env`). Cela découple le cycle de vie du code de celui des modèles/données tout en protégeant la clé API.

## Conséquences
- **Ce que cela facilite :** déployer la même image sur un autre environnement, changer de modèle ou de jeu de données en montant un autre dossier, et éviter de fuiter `MAINTAI_API_KEY` dans l'image.
- **Ce que cela rend plus difficile :** oublier `-v .../models:/app/models:ro` laisse l'API démarrer avec `model_loaded: false` et renvoie `503` sur `/v1/predict`, et oublier `--env-file .env` empêche l'authentification par clé API.
- **Ce qu'il faudra surveiller :** la présence et la lisibilité des volumes montés en lecture seule (`:ro`), la cohérence de `scikit-learn==1.8.0` avec le modèle sérialisé, et la non-inclusion de `.env`, `models/` ou `data/*.csv` dans Git.