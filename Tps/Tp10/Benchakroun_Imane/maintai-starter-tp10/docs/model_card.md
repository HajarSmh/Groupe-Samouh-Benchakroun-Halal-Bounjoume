# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume

## Ce que fait le modèle
Le modèle reçoit un relevé de capteurs d'une machine (température, vibration, charge, heures de
fonctionnement) et rend une probabilité de panne, avec une alerte quand elle atteint le seuil. C'est
une régression logistique (scikit-learn) sur des variables standardisées. Le modèle ne décide rien :
le chef d'équipe et les techniciens décident d'inspecter ou d'arrêter la machine.

## Données
Données synthétiques, générées par `python -m maintai.dataset` (aucune donnée réelle d'usine) :
5 000 relevés, quatre variables : `temperature_c` (°C), `vibration_mm_s` (mm/s), `load_pct` (% de la
capacité) et `runtime_hours` (heures cumulées). La cible `failure` vaut 1 pour 13,6 % des relevés.
Découpage stratifié : 4 000 relevés pour l'entraînement, 1 000 pour le test.

## Performances
Sur le jeu de test (1 000 relevés, 136 pannes), au seuil 0,15 : rappel 0,875 (119 pannes vues sur 136),
précision 0,500 (une alerte sur deux est une vraie panne), F1 0,636, exactitude 0,864.
La méthode « jamais de panne » a la même exactitude (0,864) mais un rappel de 0 : elle rate les 136
pannes. Mesures sans seuil : AUC 0,944, average precision 0,76.

## Seuil d'alerte
Seuil utilisé : 0,15

Choisi par le coût (ADR 009) : une panne ratée coûte 10 000 DH, une fausse alerte 1 500 DH. Sur les
1 000 relevés de test, le seuil 0,15 coûte 348 500 DH (17 pannes ratées, 119 fausses alertes), contre
433 000 DH au seuil 0,3 et 459 500 DH au seuil du meilleur F1 (0,35). Le seuil théorique vaut 0,130.

## Ce qui compte pour le modèle
Coefficients (effet d'un écart-type sur le logit) : `vibration_mm_s` 2,164, `temperature_c` 1,370,
`load_pct` 1,248, `runtime_hours` 0,718. L'importance par permutation donne le même ordre
(0,519 ; 0,171 ; 0,162 ; 0,055). Pour une alerte, `/v1/explain` donne la contribution exacte de chaque
variable au logit (base + contributions = logit), par exemple pour 72,5 °C, 6,1 mm/s, 85 % et 15 000 h :
-3,728 + 3,125 (vibration) + 1,733 (température) + 1,313 (charge) + 0,619 (heures) = 3,062, soit 0,9553.

## Limites
- Les données sont synthétiques : les performances mesurées ne disent rien d'une vraie usine, il faut
  réentraîner et mesurer à nouveau sur des relevés réels.
- Quatre variables seulement : le modèle ignore le type de machine, l'historique d'entretien, l'âge
  des pièces, la température ambiante.
- Hors des plages d'entraînement (par exemple une vibration de 40 mm/s), la régression logistique
  extrapole : la probabilité n'est plus fiable.
- Au seuil 0,15, une alerte sur deux est fausse, et environ 12 % des pannes passent encore.
- Les explications décrivent le modèle, pas la cause physique d'une panne.

## Usage prévu
Aider l'atelier à prioriser les inspections : une alerte signale une machine à vérifier en premier.
Le modèle ne doit pas servir à arrêter une machine automatiquement, ni à juger un technicien, ni à
remplacer les procédures de sécurité (vibration au-delà de 15 mm/s, température au-delà de 85 °C).
