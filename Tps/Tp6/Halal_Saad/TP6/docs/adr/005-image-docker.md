# ADR 005 : Contenu de l'image Docker de MaintAI (modèle par volume, `.dockerignore`)

Date : 09/12/2026 · Auteurs : Samouh Hajar, Benchakroune Imane, Halal Saad, Bounjoume Oussama

## Contexte
MaintAI doit tourner à l'identique sur toutes les machines de l'équipe et en production, mais son modèle change à chaque réentraînement, ses données sont volumineuses et sa clé API est secrète. Il faut décider ce qui entre dans l'image `maintai:0.4.0` (en particulier : le modèle) et ce que `.dockerignore` laisse dehors.

## Options étudiées

**Décision A : où se trouve le modèle ?**
1. Modèle copié dans l'image (`COPY models ./models`) : avantages : image autonome, un seul artefact à livrer, le modèle est lié à la version de l'image, rien à monter au lancement. Inconvénients : l'image grossit, chaque réentraînement impose un nouveau build et une nouvelle image, le même modèle est dupliqué dans chaque copie de l'image, et il est plus difficile de changer de modèle sans toucher au code.
2. Modèle monté par volume au lancement (`-v ./models:/app/models:ro`) : avantages : image plus légère et identique quel que soit le modèle, réentraînement sans rebuild (il suffit de redémarrer le conteneur), cache de build préservé, montage en lecture seule. Inconvénients : le conteneur dépend de l'hôte, l'oubli du volume donne une API qui démarre sans modèle (`/health` répond `model_loaded: false` et `/v1/predict` répond 503, cf. piège 1 du TP), et la traçabilité modèle/image n'est plus implicite (elle passe par le champ `model_version` de la réponse).

**Décision B : que laisse dehors `.dockerignore` ?**
1. Tout copier, sans `.dockerignore` : avantages : aucun fichier oublié, configuration minimale. Inconvénients : `.env` (clé API), `data/`, `models/`, `.venv/` et `mlflow.db` entreraient dans le contexte de build puis possiblement dans l'image, qui deviendrait énorme, non reproductible et dangereuse à partager.
2. Exclure explicitement ce qui n'a pas sa place dans l'image (`.venv/`, `data/`, `models/`, `.env`, `mlflow.db`, `.git/`, `dist/` et les caches `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`) : avantages : secrets et fichiers lourds hors de l'image, contexte de build minuscule (environ 1,5 ko), cache Docker non invalidé par des fichiers sans rapport. Inconvénients : il faut maintenir la liste, et un fichier utile ajouté plus tard peut être exclu par erreur ; un test (`test_docker.py`) vérifie donc sa présence.

## Décision
**A :** le modèle arrive par volume en lecture seule, il n'est pas dans l'image. La raison principale est que le modèle se réentraîne souvent (TP4, TP5) alors que le code et les dépendances changent peu : séparer les deux évite un rebuild et une image supplémentaire à chaque nouveau modèle.

**B :** `.dockerignore` exclut `.venv/`, `data/`, `models/`, `.env`, `mlflow.db`, ainsi que `.git/`, `dist/` et les caches. La raison principale est la sécurité et la reproductibilité : une clé API ou des données copiées dans une couche y restent, même supprimées ensuite, et l'image est faite pour être partagée. Le `.venv/` de Windows contient en outre des binaires inutilisables dans un conteneur Linux.

L'image ne contient donc que Python 3.11-slim, les bibliothèques aux versions exactes, le code (`maintai`, `ui`) et la commande de démarrage. Les services sont orchestrés avec Docker Compose (`api` et `ui` partagent la même image).

## Conséquences
**Ce que cela facilite :** réentraîner et changer de modèle sans rebuild ; builds rapides grâce au cache (4,4 s contre 190 s) ; image sans secret, partageable ; même environnement partout.

**Ce que cela rend plus difficile :** le lancement exige désormais des éléments extérieurs à l'image (volume `models`, volume `data`, `.env`) : un oubli donne une API sans modèle ou sans clé. L'image seule ne suffit plus à reproduire un résultat : il faut aussi savoir quel modèle a été monté.

**À surveiller :** que `/health` indique `model_loaded: true` après chaque déploiement ; que `.env`, `models/` et `data/*.csv` n'apparaissent jamais dans `git status` ni dans l'image ; que la liste de `.dockerignore` reste à jour (le test `test_docker.py` la contrôle) ; que la version de scikit-learn de l'image reste égale à celle de l'entraînement du modèle monté ; et, si la traçabilité devient critique, de revenir à un modèle versionné et étiqueté avec l'image.