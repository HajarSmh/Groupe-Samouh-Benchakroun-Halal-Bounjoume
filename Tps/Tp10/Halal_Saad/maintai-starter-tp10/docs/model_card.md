# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : G6 (Samouh Hajar, Benchakroune Imane, Halal Saad, Bounjoume Oussama)

## Ce que fait le modèle
Le modèle reçoit un relevé de quatre capteurs d'une machine et rend une probabilité de panne, entre 0 et 1. Si elle
atteint le seuil, MaintAI affiche une alerte. L'équipe de maintenance décide de la suite : le modèle n'arrête aucune machine.

C'est une régression logistique (scikit-learn, C = 1,0) sur des variables standardisées.

## Données
- Origine : données **synthétiques**, générées par `maintai/dataset.py` (graine 42). Aucune machine réelle.
- 5 000 relevés, découpés en 4 000 pour l'entraînement et 1 000 pour le test, avec la même part de pannes.
- Cible : `failure` (1 = panne), soit 678 pannes, 13,6 % des relevés.

| Variable | Sens | Unité | Plage à l'entraînement |
|---|---|---|---|
| `temperature_c` | température du moteur | °C | 28,6 à 94,5 |
| `vibration_mm_s` | vitesse de vibration | mm/s | 0,02 à 22,23 |
| `load_pct` | charge | % de la capacité nominale | 20 à 100 |
| `runtime_hours` | fonctionnement cumulé | heures | 3 à 20 000 |

## Performances
Sur les 1 000 relevés du jeu de test (136 pannes), au seuil de 0,15 :

| | MaintAI | « Jamais de panne » |
|---|---|---|
| Rappel | 0,875 | 0 |
| Précision | 0,500 | 0 (aucune alerte) |
| F1 | 0,636 | 0 |
| Exactitude | 0,864 | 0,864 |
| Pannes ratées | 17 | 136 |
| Fausses alertes | 119 | 0 |
| Coût | 348 500 DH | 1 360 000 DH |

L'exactitude est la même : elle ne permet pas de juger ce modèle. Sans seuil : AUC 0,944 et average precision 0,760.

## Seuil d'alerte
Seuil utilisé : 0,15

C'est le moins cher des 19 seuils essayés, de 0,05 à 0,95, avec une panne ratée à 10 000 DH et une fausse alerte à
1 500 DH ([ADR 009](adr/009-seuil-par-le-cout.md)). Il coûte 348 500 DH pour 1 000 relevés, contre 433 000 DH avec
l'ancien seuil de 0,30. En contrepartie, une alerte sur deux est fausse. Si ces coûts changent, le seuil est à recalculer.

## Ce qui compte pour le modèle

| Variable | Coefficient (un écart-type) | Permutation (baisse de l'average precision) |
|---|---|---|
| `vibration_mm_s` | 2,164 | 0,519 |
| `temperature_c` | 1,370 | 0,171 |
| `load_pct` | 1,248 | 0,162 |
| `runtime_hours` | 0,718 | 0,055 |

Pour une alerte précise, `POST /v1/explain` donne la part de chaque variable dans le résultat, de la plus forte à la plus
faible. Ces explications décrivent le calcul du modèle, pas la cause physique de la panne.

## Limites
- **Données synthétiques** : les performances ci-dessus ne disent rien de sûr sur un vrai atelier. Il faut mesurer de
  nouveau sur des relevés réels avant tout usage.
- **Des pannes passent encore** : 17 sur 136 dans le jeu de test, soit une sur huit.
- **Variables absentes** : le type de machine, la date du dernier entretien, la pression, le bruit et l'évolution dans le
  temps. Chaque relevé est jugé seul.
- **Hors des plages d'entraînement** : l'API accepte jusqu'à 150 °C, 50 mm/s et 100 000 h. Au-delà des plages du tableau,
  le modèle donne une probabilité sans prévenir, et rien ne garantit qu'elle soit juste.
- **Seuil choisi sur le jeu de test** : le coût annoncé est un peu optimiste.
- **Coûts supposés** : 10 000 DH et 1 500 DH viennent de l'énoncé, pas de l'atelier.

## Usage prévu
**Prévu** : aider l'équipe de maintenance à choisir les machines à vérifier en premier ; support de cours.

**À ne pas faire** : arrêter une machine automatiquement, remplacer les contrôles de sécurité ou les entretiens
programmés, déclarer une machine sûre parce qu'il n'y a pas d'alerte, ou évaluer le travail d'un technicien.
