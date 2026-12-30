"""TP10 · sprint 1 : la matrice de confusion, les métriques et le coût de chaque seuil."""
import json

import pytest

from maintai.evaluation import (
    balayer,
    cout,
    matrice_confusion,
    meilleur_seuil,
    metriques,
    seuil_theorique,
)

# 6 relevés : 3 pannes (1) et 3 machines saines (0), avec les probabilités du modèle
Y = [1, 1, 1, 0, 0, 0]
P = [0.9, 0.6, 0.2, 0.7, 0.1, 0.05]


def test_matrice_confusion_au_seuil_0_5():
    assert matrice_confusion(Y, P, 0.5) == {"vp": 2, "fp": 1, "fn": 1, "vn": 2}


def test_un_seuil_plus_bas_donne_plus_d_alertes():
    assert matrice_confusion(Y, P, 0.15) == {"vp": 3, "fp": 1, "fn": 0, "vn": 2}


def test_metriques_calculees_a_la_main():
    m = metriques({"vp": 2, "fp": 1, "fn": 1, "vn": 2})
    assert m == {"rappel": 0.667, "precision": 0.667, "f1": 0.667}


def test_metriques_sans_aucune_alerte():
    assert metriques({"vp": 0, "fp": 0, "fn": 3, "vn": 3}) == {"rappel": 0.0, "precision": 0.0, "f1": 0.0}


def test_cout():
    assert cout({"vp": 2, "fp": 1, "fn": 1, "vn": 2}, cout_panne=10000, cout_alerte=1500) == 11500


def test_balayer_et_meilleur_seuil():
    lignes = balayer(Y, P, cout_panne=10000, cout_alerte=1500, seuils=[0.15, 0.5, 0.8])
    assert [ligne["cout"] for ligne in lignes] == [1500, 11500, 20000]
    assert meilleur_seuil(lignes)["seuil"] == 0.15


def test_a_cout_egal_le_seuil_le_plus_haut():
    lignes = [{"seuil": 0.2, "cout": 100}, {"seuil": 0.4, "cout": 100}, {"seuil": 0.6, "cout": 300}]
    assert meilleur_seuil(lignes)["seuil"] == 0.4


def test_seuil_theorique():
    assert seuil_theorique(cout_panne=10000, cout_alerte=1500) == pytest.approx(0.1304, abs=1e-4)


def test_la_commande_ecrit_evaluation_json(trained_model):
    from maintai.evaluation import main

    resultat = main(["--cout-panne", "10000", "--cout-alerte", "1500"])
    ecrit = json.loads((trained_model / "models" / "evaluation.json").read_text(encoding="utf-8"))
    assert ecrit["meilleur"]["seuil"] == resultat["meilleur"]["seuil"]
    assert len(ecrit["lignes"]) == 19
