# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : Oussama Bounjoume (Groupe G6)

## Ce que fait le modèle
Le modèle reçoit un relevé de capteurs machine (`temperature_c`, `vibration_mm_s`, `load_pct`, `runtime_hours`) et retourne une probabilité de panne entre 0 et 1 ainsi qu'un booléen d'alerte selon le seuil configuré. Il s'agit d'un modèle de classification supervisée (régression logistique dans un pipeline scikit-learn) ; la décision finale d'intervention revient toujours au chef d'équipe ou au technicien.

## Données
Données synthétiques générées par `python -m maintai.dataset` (2 000 relevés par défaut pour le jeu d'entraînement/test). Les quatre variables sont : température (`°C`), vibration (`mm/s`), charge (`%`) et heures de fonctionnement (`runtime_hours`). La cible est `failure` (`0` = normal, `1` = panne), avec un découpage stratifié entraînement / test conservant le taux de panne.

## Performances
Sur le jeu de test (à compléter avec les sorties exactes de `python -m maintai.evaluation`) :
- Rappel, précision, F1 et exactitude au seuil retenu vs. méthode naïve « jamais de panne ».
- Coût métier estimé pour 1 000 relevés avec panne ratée = 10 000 DH et fausse alerte = 1 500 DH.

## Seuil d'alerte
Seuil utilisé : 0,15 (à ajuster avec la valeur exacte de `MAINTAI_THRESHOLD` dans `maintai/config.py`).

Le seuil est choisi pour minimiser le coût métier asymétrique (une panne ratée coûte bien plus cher qu'une fausse alerte), conformément à `docs/adr/009-seuil-par-le-cout.md`.

## Ce qui compte pour le modèle
L'importance globale (coefficients et permutation via `python -m maintai.explain`) met en évidence l'influence des variables de contrainte mécanique et thermique (`vibration_mm_s`, `temperature_c`, `load_pct`, `runtime_hours`). Pour chaque alerte, l'endpoint `POST /v1/explain` fournit la probabilité ainsi que la contribution additive de chaque variable au score logit.

## Limites
1. **Données synthétiques** : le jeu de données ne capture pas les bruits de capteurs, pannes rares ou arrêts planifiés d'une usine réelle.
2. **Variables absentes** : l'historique de maintenance récent, la qualité des huiles ou le type de pièce usinée ne sont pas pris en compte.
3. **Domaine de validité** : les prédictions hors des plages d'entraînement peuvent être mal calibrées.

## Usage prévu
Aide à la priorisation des inspections de maintenance préventive par l'équipe atelier. Ne doit pas être utilisé pour déclencher automatiquement un arrêt d'urgence ou remplacer une inspection physique de sécurité.