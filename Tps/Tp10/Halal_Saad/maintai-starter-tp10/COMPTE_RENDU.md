# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G6  ·  **Membres :** Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama  ·  **Date :** 30/12/2026 18h02

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
==================================================== 28 failed, 105 passed, 4 warnings in 62.99s (0:01:02) ====================================================
```

Le 28e échec venait du `ci.yml` de la racine, qui pointait encore vers le TP9. Après l'avoir remplacé par celui du TP10 (avec notre chemin `Tps/Tp10/Halal_Saad/maintai-starter-tp10`) :

```
27 failed, 106 passed, 4 warnings in 60.85s (0:01:00)
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

- Prédiction : **plus bas que 0,3**. Une panne ratée coûte presque 7 fois une fausse alerte (10 000 / 1 500) : mieux vaut accepter plusieurs fausses alertes pour éviter une seule panne ratée. Il faut donc alerter plus tôt, avec un seuil plus bas.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    m = {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            m["vp"] += 1
        elif alerte:
            m["fp"] += 1
        elif y == 1:
            m["fn"] += 1
        else:
            m["vn"] += 1
    return m


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    pannes, alertes = m["vp"] + m["fn"], m["vp"] + m["fp"]
    rappel = m["vp"] / pannes if pannes else 0.0            # la part des pannes que le modèle voit
    precision = m["vp"] / alertes if alertes else 0.0       # la part des alertes qui sont de vraies pannes
    somme = rappel + precision
    f1 = 2 * rappel * precision / somme if somme else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # Alerter vaut la peine quand p × cout_panne > (1 - p) × cout_alerte
    return cout_alerte / (cout_alerte + cout_panne)
```

`python -m pytest tests/test_evaluation.py` : **9 passed**.

Sortie de `python -m maintai.evaluation` :

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | **0,15** |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | **348 500** |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

- Le F1 ne connaît pas les prix : il traite une panne ratée et une fausse alerte de la même façon. Pour l'atelier, une panne ratée coûte 6,7 fois plus. En passant de 0,35 à 0,15, on ajoute 66 fausses alertes (+99 000 DH), mais on évite 21 pannes ratées (−210 000 DH) : le F1 baisse de 0,683 à 0,636, et l'atelier économise pourtant 111 000 DH.

## 3. Sprint 2 : expliquer le modèle

**Prédiction.** Dans quel ordre les quatre variables compteront-elles ?

- Prédiction : **vibration, température, charge, heures**. Dans la règle de `maintai/dataset.py`, on ne peut pas comparer les coefficients directement, car les unités diffèrent. On multiplie donc chacun par l'écart-type de sa variable : vibration 0,6 × 2,12 = 1,27 ; température 0,08 × 10 = 0,80 ; charge 0,03 × 23,1 = 0,69 ; heures 0,00008 × 5 774 = 0,46.

Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

- Oui, les deux ordres sont identiques : vibration (2,164 ; 0,519), température (1,370 ; 0,171), charge (1,248 ; 0,162), heures (0,718 ; 0,055). C'est l'ordre de notre prédiction.
- Les rapports sont aussi ceux de la règle : la vibration pèse 1,58 fois la température dans le modèle (2,164 / 1,370), et 1,59 fois dans la règle (1,27 / 0,80). Température et charge sont très proches en permutation : leur ordre pourrait s'inverser avec un autre jeu de test.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    coefs = model.named_steps["clf"].coef_[0]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, coefs)}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]      # le relevé standardisé
    apports = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])                   # le logit d'un relevé moyen
    logit = base + sum(apports.values())              # la somme se fait avant les arrondis
    triees = sorted(apports.items(), key=lambda kv: abs(kv[1]), reverse=True)
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees},
        "logit": round(logit, 3),
        "probabilite": round(1 / (1 + math.exp(-logit)), 4),
    }


# maintai/api/main.py
@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))
```


Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain
{"temperature_c": 68, "vibration_mm_s": 5.2, "load_pct": 45, "runtime_hours": 12000}

200
{"probabilite": 0.2749, "base": -3.728,
 "contributions": {"vibration_mm_s": 2.214, "temperature_c": 1.116, "load_pct": -0.819, "runtime_hours": 0.246}}

POST /v1/predict, le même relevé :
{"failure_probability": 0.2749, "alert": true, "threshold": 0.15, "model_version": "2026-12-30T14:10:32Z"}
```

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    plus_use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}      # une seule variable change
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert list(inverse) != list(NORMAL)              # l'ordre a vraiment changé
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` (journal et dérive) |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_assistant_api.py`, `test_explain_api.py` |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_ui.py`, `test_cli.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : **oui**.

`python -m pytest`, version 1.0.0 : **133 passed**. `ruff check maintai tests ui` : aucune erreur.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :
 - À renseigner après publication de la branche/tag `v1.0.0` sur le dépôt GitHub.

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
   - Non. L'exactitude donne le même poids à toutes les erreurs, et 86,4 % des relevés sont sans panne : ne jamais alerter suffit pour obtenir 0,864. Mais cette méthode rate les 136 pannes du jeu de test (1 360 000 DH), alors que le modèle au seuil 0,15 en voit 119 et coûte 348 500 DH. Les mesures sans seuil le confirment : AUC 0,944 et average precision 0,760, contre 0,5 et 0,136 pour un modèle sans information.

2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
   - 0,5 ne serait un bon choix que si les deux erreurs coûtaient pareil. Ici, à 0,5, on évite des fausses alertes (28 au lieu de 119), mais on rate 58 pannes sur 136 au lieu de 17. Le coût passe de 348 500 à 622 000 DH pour 1 000 relevés, soit 273 500 DH de plus. Le seuil théorique est 1 500 / 11 500 = 0,130, bien loin de 0,5.

3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
   - Notre calcul utilise un coefficient par variable et un logit qui est une simple somme. Une forêt n'a ni coefficients, ni intercept : elle fait la moyenne de 200 arbres, et l'effet d'une variable y dépend des autres (seuils, interactions). On peut toujours partager la prédiction avec des valeurs SHAP, mais il faut un autre algorithme (TreeSHAP), et la base devient la prédiction moyenne.

4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?
   - Le code n'a pas changé, c'est le modèle appris qui est différent, donc probablement les données : colonne dans une autre unité, étiquettes inversées, trop peu de pannes, ou capteur défaillant. Par exemple, si le test de direction échoue pour la vibration, le modèle a appris que vibrer plus réduit le risque. Il faut bloquer la livraison, comparer les données (`data_md5` dans MLflow, `python -m maintai.drift`) et garder l'ancien modèle, sans modifier le test pour le faire passer.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :
-

## 8. Ce qui reste flou

- Rien.
