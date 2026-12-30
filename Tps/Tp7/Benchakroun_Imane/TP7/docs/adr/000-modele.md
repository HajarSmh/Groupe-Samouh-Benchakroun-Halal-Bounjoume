# ADR 006 : Déploiement de MaintAI et retour arrière

Date : 18/12/2026 · Auteurs : Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume

## Contexte
Le chef de projet veut que la version en service soit une version testée, et qu'on puisse la
remplacer par la précédente en une minute. Le PC de déploiement n'a ni Python, ni le code :
il faut décider comment l'image et le modèle y arrivent, et comment revenir en arrière.

## Options étudiées
1. **Construire l'image sur le PC de déploiement** (`git clone`, puis `docker compose up --build`)
   - Avantages : pas de registre, pas de publication ; le code est toujours le plus récent.
   - Inconvénients : il faut Git et le code source sur le serveur ; chaque build dure plusieurs
     minutes (environ 3 min ici) ; l'image construite n'est pas forcément celle que la CI a
     testée ; revenir en arrière demande un `git checkout` puis un nouveau build.
2. **Télécharger une image publiée par la CI** (ghcr.io, tag `v*`), avec le modèle de l'artefact
   du même run, monté par un volume ; la version choisie par une ligne du `.env`
   (`MAINTAI_IMAGE=ghcr.io/.../maintai:v0.5.0`)
   - Avantages : l'image en service est exactement celle qui a passé les tests ; le serveur n'a
     besoin que de Docker, de `compose.yaml` et du `.env` ; les anciennes versions restent sur
     le registre : changer de version ou revenir en arrière = modifier une ligne et relancer.
   - Inconvénients : il faut un registre (et rendre le paquet public, ou gérer une
     connexion) ; le modèle arrive à part (artefact à télécharger et à dézipper au bon endroit) :
     on peut se tromper d'artefact ou de dossier (`model_loaded: false`).

## Décision
Nous retenons l'option 2. La CI construit et teste l'image à chaque pull request ; pour un tag
`v*` seulement, elle la publie sur ghcr.io. Sur le PC de déploiement, `deploy/compose.yaml`
télécharge l'image indiquée par `MAINTAI_IMAGE` dans `.env`, et monte `models/` (artefact
`maintai-modele` du même run) en lecture seule.

**Retour arrière :** remettre l'ancien tag dans `.env`
(`MAINTAI_IMAGE=.../maintai:v0.5.0`), puis `docker compose up -d`. Docker récupère l'image
précédente (déjà en cache ou sur ghcr.io) et recrée le conteneur en quelques secondes.

Raison principale : c'est la seule option où la version en service est garantie identique à la
version testée, et où le retour arrière tient en une ligne, ce qui répond aux deux exigences du
chef de projet.

## Conséquences
- Facile : déployer, mettre à jour et revenir en arrière sans Python ni code sur le serveur ;
  chaque version déployée correspond à un tag Git et à un run vert.
- Plus difficile : publier une nouvelle version demande une pull request verte, une fusion et un
  tag ; le paquet ghcr.io doit être rendu public (sinon `unauthorized`).
- Ce que ce choix coûte : le modèle et l'image voyagent séparément. Un retour arrière de l'image
  ne remet pas l'ancien modèle : il faut garder l'artefact de chaque version et remettre le bon
  `models/` avec la bonne image.
- À surveiller : `/health` après chaque changement (`model_loaded: true`), la dérive des relevés
  reçus (`python -m maintai.drift` dans le conteneur), et la version affichée dans `/docs`.
