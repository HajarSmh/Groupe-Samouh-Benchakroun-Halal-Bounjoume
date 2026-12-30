# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : G6 (Samouh Hajar, Benchakroune Imane, Halal Saad, Bounjoume Oussama)

## Ce que fait le modèle
Il reçoit un relevé de quatre capteurs et rend une probabilité de panne, avec une alerte si elle atteint le seuil. C'est une régression logistique sur des variables standardisées. Le modèle ne décide de rien : c'est le chef d'équipe qui choisit d'intervenir ou non.

## Données
Données **synthétiques**, créées par `maintai/dataset.py` : 5 000 relevés, sans aucune mesure réelle.

| Variable | Unité | Plage observée |
|---|---|---|
| `temperature_c` | °C | 23,5 à 94,5 |
| `vibration_mm_s` | mm/s | 0,02 à 22,23 |
| `load_pct` | % de la capacité nominale | 20 à 100 |
| `runtime_hours` | heures cumulées | 3 à 20 000 |

Cible : `failure` (1 = panne), 13,6 % des relevés. Découpage stratifié : 4 000 relevés pour l'entraînement, 1 000 pour le test, dont 136 pannes.

## Performances
Sur le jeu de test, au seuil 0,15 :

| | MaintAI | « Jamais de panne » |
|---|---|---|
| Rappel | 0,875 | 0 |
| Précision | 0,500 | 0 (aucune alerte) |
| F1 | 0,636 | 0 |
| Exactitude | 0,864 | 0,864 |
| Coût pour 1 000 relevés | 348 500 DH | 1 360 000 DH |

L'exactitude est la même, mais MaintAI voit 119 pannes sur 136 et l'autre méthode aucune.

## Seuil d'alerte
Seuil utilisé : 0,15

C'est le moins cher des 19 seuils testés, avec 10 000 DH par panne ratée et 1 500 DH par fausse alerte (ADR 009). Pour 1 000 relevés : 238 alertes, dont 119 fausses, et 17 pannes ratées. Coût : 348 500 DH, au lieu de 433 000 DH au seuil 0,3.

## Ce qui compte pour le modèle

| Variable | Coefficient | Permutation |
|---|---|---|
| `vibration_mm_s` | 2,164 | 0,519 |
| `temperature_c` | 1,370 | 0,171 |
| `load_pct` | 1,248 | 0,162 |
| `runtime_hours` | 0,718 | 0,055 |

Les deux méthodes donnent le même ordre. Pour une alerte précise, `/v1/explain` montre ce que chaque variable ajoute ou retire au risque. Cela explique le calcul du modèle, pas la cause physique de la panne.

## Limites
- Les données sont synthétiques : les performances sur de vraies machines sont inconnues.
- Une alerte sur deux est fausse, et 17 pannes sur 136 sont ratées.
- Des informations utiles manquent : type de machine, historique d'entretien, pression, bruit.
- Chaque relevé est jugé seul : le modèle ne voit pas une dégradation progressive.
- L'API accepte des valeurs hors des plages d'entraînement (jusqu'à 150 °C ou 100 000 h) : la prédiction n'y est pas fiable.
- Le seuil a été choisi sur le jeu de test et dépend de coûts supposés.

## Usage prévu
Aider l'atelier à choisir les machines à vérifier en premier.

À ne pas faire : arrêter une machine automatiquement, remplacer l'entretien prévu ou les règles de sécurité, conclure qu'une machine sans alerte est sans danger, ou l'utiliser sur de vraies machines sans l'avoir réentraîné et mesuré sur leurs données.
