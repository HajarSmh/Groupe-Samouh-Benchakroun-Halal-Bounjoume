# ADR 006 : déployer MaintAI avec ghcr.io, l'artefact CI et Docker Compose

**Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 16/12/2026 22h19

## Contexte
L'API FastAPI et l'interface Streamlit de MaintAI doivent tourner sur un PC qui ne dispose que de Docker, sans code source, ni entraînement, ni tests. Ce PC doit exécuter une version testée et pouvoir revenir rapidement à la précédente.

## Options étudiées
1. **Construire l'image sur le PC de déploiement** : aucun registre nécessaire, mais il faut y copier le code, et l'image obtenue n'est pas forcément celle qui a été testée.
2. **Télécharger une image publiée sur ghcr.io** : la version vient du pipeline testé et le retour arrière est simple, mais il faut accéder au registre et copier le modèle à part.

## Décision
Nous retenons l'option 2, car le PC de déploiement doit seulement exécuter une version testée.

- **Image :** pour un tag `v*`, GitHub Actions vérifie le style (`ruff`), entraîne le modèle, lance `pytest`, construit l'image puis la publie sous `ghcr.io/saadhalal701/maintai:<tag>`, avec `GITHUB_TOKEN` et la permission `packages: write`.
- **Modèle et données :** l'image ne les contient pas. `models/` et `data/sensors.csv` viennent de l'artefact `maintai-modele` ; on les place à côté de `compose.yaml` et ils sont montés en lecture seule. Le dossier `logs/` est monté en écriture.
- **Configuration :** le fichier `.env`, exclu de Git, contient `MAINTAI_IMAGE`, `MAINTAI_API_KEY` et `MAINTAI_CORS_ORIGINS`.
- **Retour arrière :** on remet l'ancien tag dans `MAINTAI_IMAGE`, puis on lance `docker compose up -d`.

## Conséquences
- **Plus facile :** installer, mettre à jour et revenir en arrière. Le PC de déploiement reste léger.
- **Plus difficile :** le modèle et les données sont copiés à la main, le PC doit pouvoir joindre `ghcr.io` (sauf image déjà en cache) et le service peut être brièvement coupé au redémarrage.
- **À surveiller :** changer le tag ne change pas le modèle, il faut donc conserver l'ancien artefact pour pouvoir le remettre. Il faut aussi suivre `/health`, les journaux et la dérive des données.