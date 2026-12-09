# ADR 005 : Contenu de l'image Docker de MaintAI

Date : 09/12/2026 · Auteurs :Imane Benchakroun

## Contexte
MaintAI doit tourner sur un serveur où personne ne prépare de `.venv` : nous l'emballons dans une
image Docker (`maintai:0.4.0`). Il faut décider ce qui entre dans l'image et ce qui arrive au
lancement, sachant que le modèle et les données changent sans nouveau code (séance 7) et que
l'image peut être partagée.

## Options étudiées

### Décision 1 : le modèle dans l'image ou par un volume ?

1. Modèle copié dans l'image (`COPY models ./models`)
   - Gain : une seule chose à livrer ; le conteneur marche tout de suite, sans volume ; l'image
     et le modèle restent ensemble, on ne peut pas se tromper de modèle.
   - Perte : chaque nouveau modèle (ré-entraînement, autre seuil, dérive des données) oblige à
     reconstruire et redistribuer l'image ; l'image grossit ; le modèle n'est plus suivi par
     MLflow mais caché dans une image.
2. Modèle monté au lancement par un volume (`-v ./models:/app/models:ro`)
   - Gain : on change de modèle sans reconstruire l'image ; même image pour tous les modèles ;
     le modèle reste celui suivi par MLflow et DVC ; lecture seule (`:ro`) : le conteneur ne
     peut pas le modifier.
   - Perte : il faut penser au volume ; sans lui, l'API démarre mais répond 503
     (`model_loaded: false`, vérifié au piège 1).

### Décision 2 : ce que `.dockerignore` laisse dehors

1. Tout copier (pas de `.dockerignore`)
   - Gain : rien à maintenir, aucun fichier oublié.
   - Perte : la clé `.env` entre dans l'image (n'importe qui ayant l'image peut la lire) ;
     l'image contient `.venv/`, les données, `mlflow.db`, `mlruns/`, `.dvc/`, `.git/` : elle
     devient très lourde et le build est lent (contexte énorme envoyé à Docker).
2. Exclure ce qui est lourd, local ou secret : `.venv/`, `data/`, `models/`, `.env`, `mlflow.db`,
   `mlruns/`, `.dvc/`, `.git/`, `tests/`, caches, `dist/`, `build/`
   - Gain : image plus légère (1,13 GB) et partageable sans secret ; contexte de build petit ;
     l'image ne contient que ce qui sert à faire tourner l'API et l'interface.
   - Perte : les tests ne peuvent pas tourner dans l'image ; il faut tenir la liste à jour quand
     un nouveau fichier lourd ou secret apparaît.

## Décision
- **Le modèle arrive par un volume en lecture seule**, pas dans l'image. Raison principale : le
  modèle change sans nouveau code (ré-entraînement, choix du seuil, dérive des données) ; avec
  un volume, on met à jour le modèle sans reconstruire ni redistribuer l'image.
- **Le `.dockerignore` exclut les données, le modèle, le secret, MLflow, DVC, `.venv/`, `.git/`
  et les tests.** Raison principale : une image se partage, elle ne doit jamais contenir de
  secret, et elle doit rester aussi légère que possible.
- La clé API arrive au lancement par `--env-file .env` (`env_file: .env` dans Compose).

## Conséquences
- Une même image `maintai:0.4.0` sert pour tous les modèles ; un nouveau modèle = remplacer le
  contenu de `models/` et redémarrer le conteneur.
- Le build reste rapide après une modification du code (3,6 s grâce au cache, contre 226 s au
  premier build).
- Le lancement est un peu plus long à écrire (volume, `--env-file`) : `compose.yaml` le rend
  simple et évite d'oublier le volume.
- À surveiller : le modèle monté doit avoir été entraîné avec scikit-learn 1.8.0, la version
  figée dans `requirements-docker.txt` ; et le dossier `models/` doit exister sur la machine
  avant le lancement, sinon l'API répond 503.
