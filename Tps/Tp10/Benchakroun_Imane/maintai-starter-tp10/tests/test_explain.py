"""TP10 · sprint 2 : expliquer le modèle, en général et pour un relevé."""
import math

import joblib
import pandas as pd
import pytest

from maintai.config import FEATURES
from maintai.explain import contributions, importance_globale, importance_permutation

RELEVE = {"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}


@pytest.fixture
def model(trained_model):
    return joblib.load(trained_model / "models" / "model.joblib")


def test_importance_globale_une_valeur_par_variable(model):
    imp = importance_globale(model)
    assert list(imp) == FEATURES
    assert all(v > 0 for v in imp.values())          # chaque variable augmente le risque


def test_la_vibration_compte_le_plus(model):
    imp = importance_globale(model)
    assert max(imp, key=imp.get) == "vibration_mm_s"


def test_importance_par_permutation(model, trained_model):
    from maintai.data import load_data, split

    _, X_test, _, y_test = split(load_data(trained_model / "sensors.csv"))
    imp = importance_permutation(model, X_test, y_test, n_repeats=3)
    assert max(imp, key=imp.get) == "vibration_mm_s"


def test_base_plus_contributions_donne_la_probabilite_du_modele(model):
    e = contributions(model, RELEVE)
    logit = e["base"] + sum(e["contributions"].values())
    assert logit == pytest.approx(e["logit"], abs=0.01)
    attendu = model.predict_proba(pd.DataFrame([RELEVE])[FEATURES])[0, 1]
    assert e["probabilite"] == pytest.approx(attendu, abs=1e-3)
    assert 1 / (1 + math.exp(-e["logit"])) == pytest.approx(attendu, abs=1e-3)


def test_les_contributions_sont_triees_de_la_plus_forte(model):
    valeurs = list(contributions(model, RELEVE)["contributions"].values())
    assert [abs(v) for v in valeurs] == sorted((abs(v) for v in valeurs), reverse=True)


def test_un_releve_moyen_n_a_presque_aucune_contribution(model):
    moyen = dict(zip(FEATURES, model.named_steps["scale"].mean_))
    e = contributions(model, moyen)
    assert all(abs(v) < 1e-6 for v in e["contributions"].values())
    assert e["logit"] == pytest.approx(e["base"], abs=1e-3)
