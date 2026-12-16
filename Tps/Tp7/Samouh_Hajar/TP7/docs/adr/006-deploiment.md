# ADR 006 : déployer MaintAI avec ghcr.io et Docker Compose

Date : 16/12/2026 · Auteur : Hajar Samouh

## Contexte

MaintAI (API FastAPI et interface Streamlit) doit tourner sur un PC qui n'a que Docker, sans le code source ni Python. Ce PC doit utiliser une version testée, et pouvoir revenir rapidement à la précédente.

## Options étudiées

1. **Construire l'image sur le PC de déploiement** : pas besoin de registre, mais il faut y copier le code, et l'image n'est pas forcément celle qui a été testée.
2. **Télécharger une image publiée sur ghcr.io** : la version vient du pipeline testé et le retour arrière est simple, mais il faut accéder au registre et copier le modèle à part.

## Décision

Nous retenons l'option 2, car le PC de déploiement doit seulement exécuter une version testée.

- **Image :** quand on pousse un tag `v*`, GitHub Actions vérifie le style, entraîne le modèle, lance les tests, puis publie `ghcr.io/<compte>/maintai:<tag>`. La publication utilise `GITHUB_TOKEN`.
- **Modèle et données :** l'image ne les contient pas. On télécharge l'artefact `maintai-modele`, puis on place `models/` et `data/sensors.csv` à côté de `compose.yaml`. Ils sont montés en lecture seule.
- **Configuration :** le fichier `.env` contient `MAINTAI_IMAGE`, `MAINTAI_API_KEY` et `MAINTAI_CORS_ORIGINS`. Il n'est pas ajouté à Git.
- **Retour arrière :** on remet l'ancien tag dans `MAINTAI_IMAGE`, puis on lance `docker compose up -d`.

## Conséquences

- **Plus facile :** installer, mettre à jour et revenir en arrière. Le PC de déploiement reste léger.
- **Plus difficile :** le modèle et les données doivent être copiés à la main. Le service peut être coupé quelques instants au redémarrage.
- **À surveiller :** changer le tag ne change pas le modèle. Il faut garder l'ancien artefact pour pouvoir le remettre aussi. Il faut également surveiller `/health`, les journaux et la dérive des données.
- **Accès au registre :** le PC doit pouvoir joindre `ghcr.io`, sauf si l'image est déjà en cache.