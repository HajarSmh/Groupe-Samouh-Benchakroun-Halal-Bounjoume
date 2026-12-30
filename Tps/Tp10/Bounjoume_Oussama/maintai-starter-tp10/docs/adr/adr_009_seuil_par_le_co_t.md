# ADR 009 : choix du seuil d'alerte par le coût métier

Date : 30/12/2026 · Auteurs : Oussama Bounjoume (Groupe G6)

## Contexte
MaintAI produit une probabilité de panne pour chaque relevé de capteurs. Une panne non détectée (faux négatif) coûte 10 000 DH en arrêt machine, tandis qu'une fausse alerte (faux positif) coûte 1 500 DH en inspection inutile. Il faut fixer un seuil d'alerte qui reflète cette asymétrie plutôt qu'un seuil arbitraire.

## Options étudiées
1. **Seuil 0,50 (défaut naïf)** : équilibre théorique sans tenir compte du déséquilibre des classes ni de l'asymétrie des coûts ; risque élevé de pannes ratées.
2. **Seuil 0,30 (référence précédente)** : améliore le rappel par rapport à 0,50 mais reste supérieur au ratio de coûts métier.
3. **Seuil du meilleur F1** : optimise symétriquement précision et rappel, sans minimiser le coût total en DH.
4. **Seuil optimisé par le coût (ratio 1 500 / 10 000 = 0,15)** : minimisation directe de la fonction de coût sur les probabilités prédites (à confirmer avec la sortie exacte de `python -m maintai.evaluation`).

## Décision
Retenir le **seuil minimisant le coût métier** (seuil théorique autour de **0,15** pour 10 000 DH / 1 500 DH), car il aligne directement la règle de décision sur l'impact financier réel pour l'atelier.

## Conséquences
- **Facilite** : réduction forte des pannes critiques non détectées et justification chiffrée auprès de la direction technique.
- **Rend plus difficile** : augmentation du nombre total d'alertes à traiter par l'équipe de maintenance (plus d'inspections préventives).
- **À surveiller** : la dérive des données (`maintai.drift`), la calibration des probabilités après réentraînement et l'évolution réelle des coûts d'arrêt/inspection.