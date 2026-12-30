"""Expliquer le modèle : quelles variables comptent en général, et pourquoi telle alerte.

Le modèle est une régression logistique sur des variables standardisées. Pour un tel modèle, les valeurs
SHAP se calculent exactement : la contribution d'une variable est son coefficient multiplié par sa valeur
standardisée. Base + somme des contributions = le logit, et sigmoïde(logit) = la probabilité du modèle.

Usage : python -m maintai.explain
        python -m maintai.explain --temperature 72.5 --vibration 6.1 --charge 85 --heures 15000
"""
import argparse
import math  # noqa: F401  (TP10 · sprint 2 : math.exp pour la sigmoïde)
import sys

import joblib
import pandas as pd
from sklearn.inspection import permutation_importance

from maintai.config import FEATURES, SEED, get_settings
from maintai.data import load_data, split


def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    # TP10 · sprint 2 : le classifieur est model.named_steps["clf"] ; ses coefficients sont dans clf.coef_[0],
    #   dans l'ordre de FEATURES. Rendre {variable: coefficient arrondi à 3 chiffres}.
    raise NotImplementedError("TP10 · sprint 2 : importance_globale")


def importance_permutation(model, X, y, n_repeats: int = 10) -> dict:
    """La baisse de précision moyenne (average precision) quand on mélange une variable."""
    r = permutation_importance(model, X, y, scoring="average_precision", n_repeats=n_repeats, random_state=SEED)
    return {f: round(float(v), 3) for f, v in zip(FEATURES, r.importances_mean)}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    # TP10 · sprint 2 :
    #   1. z : le relevé standardisé, model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    #   2. la contribution de chaque variable : son coefficient × sa valeur standardisée
    #   3. base = clf.intercept_[0] ; logit = base + somme des contributions ; probabilité = 1 / (1 + e^(-logit))
    #   4. rendre {"base": ..., "contributions": {...}, "logit": ..., "probabilite": ...}
    #      contributions triées de la plus forte à la plus faible en valeur absolue ;
    #      base, contributions et logit arrondis à 3 chiffres, probabilité à 4
    raise NotImplementedError("TP10 · sprint 2 : contributions")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m maintai.explain")
    p.add_argument("--temperature", type=float, default=72.5)
    p.add_argument("--vibration", type=float, default=6.1)
    p.add_argument("--charge", type=float, default=85.0)
    p.add_argument("--heures", type=float, default=15000)
    a = p.parse_args(sys.argv[1:] if argv is None else argv)
    s = get_settings()
    model = joblib.load(s.model_path)
    _, X_test, _, y_test = split(load_data(s.data_path))
    print("Coefficients (effet d'un écart-type sur le logit) :", importance_globale(model))
    print("Importance par permutation (baisse de l'average precision) :", importance_permutation(model, X_test, y_test))
    releve = {"temperature_c": a.temperature, "vibration_mm_s": a.vibration, "load_pct": a.charge,
              "runtime_hours": a.heures}
    e = contributions(model, releve)
    print(f"Relevé : {releve}")
    print(f"  base (relevé moyen) : {e['base']:+.3f}")
    for f, v in e["contributions"].items():
        print(f"  {f:16s} {v:+.3f}")
    print(f"  logit = {e['logit']:+.3f}  ->  probabilité {e['probabilite']:.4f}")
    print(f"  le modèle donne : {model.predict_proba(pd.DataFrame([releve])[FEATURES])[0, 1]:.4f}")


if __name__ == "__main__":
    main()
