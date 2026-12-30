# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume  ·  **Membres :** Imane Benchakroun ·  **Date :** 30/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
=================================== 28 failed, 105 passed, 4 warnings in 59.57s ===================================
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas que 0,3. Une panne ratée (10 000 DH) coûte presque 7 fois plus qu'une fausse alerte
(1 500 DH) : il vaut mieux alerter plus tôt, quitte à avoir plus de fausses alertes. Le seuil
théorique vaut 1 500 / (1 500 + 10 000) ≈ 0,13.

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
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte

def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    return cout_alerte / (cout_alerte + cout_panne)

```

Sortie de `python -m maintai.evaluation` :

```
seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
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

```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 (F1 = 0,683) | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 compte une panne ratée et une fausse alerte comme si elles coûtaient pareil. Ici, une panne
ratée coûte 10 000 DH et une fausse alerte 1 500 DH, presque 7 fois moins. Au seuil 0,35, le modèle
rate 38 pannes (380 000 DH) pour éviter des fausses alertes peu chères. Au seuil 0,15, il ne rate plus
que 17 pannes, au prix de 119 fausses alertes : 348 500 DH, soit 111 000 DH de moins qu'au meilleur
F1. Le seuil mesuré (0,15) est proche du seuil théorique 1 500 / (1 500 + 10 000) = 0,130.

## 3. Sprint 2 : expliquer le modèle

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

Oui, le même ordre dans les deux cas : vibration, température, charge, heures de fonctionnement.
C'est l'ordre attendu : dans la règle de `maintai/dataset.py`, un écart-type de vibration pèse le
plus (0,6 × 2,1 ≈ 1,3), devant la température (0,08 × 10 = 0,8), la charge (0,03 × 23 ≈ 0,7) et les
heures (0,00008 × 5 800 ≈ 0,46). La permutation, qui ne regarde pas les coefficients, confirme que
la vibration est de loin la variable dont le modèle a le plus besoin.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    contrib = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(contrib.values())
    tri = dict(sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True))
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in tri.items()},
        "logit": round(logit, 3),
        "probabilite": round(1 / (1 + math.exp(-logit)), 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API")
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(probabilite=e["probabilite"], base=e["base"], contributions=e["contributions"])
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain  {"temperature_c": 85, "vibration_mm_s": 9, "load_pct": 95, "runtime_hours": 19000}
-> 200
{"probabilite":0.9998,"base":-3.728,"contributions":{"vibration_mm_s":6.06,"temperature_c":3.447,"load_pct":1.846,"runtime_hours":1.115}}
```

Vérification : -3,728 + 6,060 + 3,447 + 1,846 + 1,115 = 8,740, et 1 / (1 + e^-8,74) = 0,9998, la
probabilité rendue.

« Cette machine est en alerte (99,98 % de risque de panne) surtout à cause de sa vibration de
9 mm/s, qui pèse presque deux fois plus que sa température de 85 °C ; il faut la faire inspecter en
priorité, en commençant par les roulements et les fixations. » Les contributions décrivent ce qui
fait réagir le modèle, pas la cause physique de la panne : c'est l'inspection qui la confirmera.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    plus_use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Dernière ligne de `python -m pytest` :

```
========================== 1 failed, 132 passed, 4 warnings in 57.82s ==========================
```

Le seul échec est `test_ci.py::test_workflow_works_in_the_project_folder` : le `ci.yml` à la racine
du dépôt du groupe pointe vers le dossier TP8 de Hajar, pas vers le mien.

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` (dérive des relevés) |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_comportement.py`, `test_explain.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_monitoring.py` (`/stats`) |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_cli.py`, `test_ui.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_llm.py`, `test_rag.py`, `test_answer.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

Pas encore fait : le tag se pose après la fusion de la pull request sur `main`, une fois pour tout le
groupe. Notre dépôt n'a pas de pull request possible vers `main` (historiques sans rapport avec `dev`).

## 5. Décision : l'ADR 009 « le seuil par le coût »

Dans `docs/adr/009-seuil-par-le-cout.md`. Coûts retenus : 10 000 DH par panne ratée, 1 500 DH par
fausse alerte. Seuil choisi : 0,15 (le moins cher), contre 0,3 avant et 0,35 au meilleur F1. Pour
1 000 relevés : 348 500 DH au lieu de 433 000 DH ; 238 alertes au lieu de 164, mais 17 pannes ratées
au lieu de 34.

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
   Non. L'exactitude trompe quand la panne est rare (13,6 %) : « jamais de panne » a 0,864 en ratant
   les 136 pannes (rappel 0). Le modèle, au seuil 0,15, en voit 119 sur 136 (rappel 0,875). Les
   mesures sans seuil le confirment : AUC 0,944, average precision 0,76.

2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
   Que le seuil dépend du coût des erreurs, pas du milieu. À 0,5, le modèle rate 58 pannes sur 136
   pour 1 000 relevés : 622 000 DH, contre 348 500 DH à 0,15. Avec une panne ratée à 10 000 DH et une
   fausse alerte à 1 500 DH, le seuil théorique est 1 500 / 11 500 = 0,13.

3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
   La régression logistique additionne coefficient × valeur pour chaque variable : chaque variable a
   une contribution séparée. Une forêt aléatoire combine les variables dans des arbres (une
   température compte autrement selon la vibration) : il n'y a pas de coefficient par variable, et
   il faut des méthodes approchées (SHAP pour les arbres, LIME).

4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?
   Le code est juste, mais le modèle a changé : nouvelles données, autres réglages ou seuil, et il a
   appris quelque chose de faux (par exemple une vibration plus forte qui baisse le risque) ou il est
   passé sous le niveau minimal convenu. Les tests unitaires vérifient le code ; les tests de
   comportement vérifient ce que le modèle a appris.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

…

## 8. Ce qui reste flou

…
