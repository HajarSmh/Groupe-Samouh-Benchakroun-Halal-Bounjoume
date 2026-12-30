"""TP10 · sprint 3 : la fiche du modèle (model card) est complète et dit la même chose que le code."""
import re
from pathlib import Path

from maintai import __version__
from maintai.config import FEATURES, get_settings

FICHE = Path(__file__).resolve().parent.parent / "docs" / "model_card.md"
SECTIONS = [
    "## Ce que fait le modèle",
    "## Données",
    "## Performances",
    "## Seuil d'alerte",
    "## Ce qui compte pour le modèle",
    "## Limites",
    "## Usage prévu",
]


def texte() -> str:
    return FICHE.read_text(encoding="utf-8")


def test_la_fiche_existe_et_a_toutes_ses_sections():
    t = texte()
    for s in SECTIONS:
        assert s in t, f"section manquante : {s}"


def test_la_fiche_est_remplie():
    assert "TODO" not in texte()


def test_la_fiche_donne_la_version_du_code():
    assert f"Version : {__version__}" in texte()


def test_la_fiche_donne_le_seuil_du_code(monkeypatch):
    monkeypatch.delenv("MAINTAI_THRESHOLD", raising=False)
    m = re.search(r"Seuil utilisé : ([0-9]+,[0-9]+)", texte())
    assert m, "écrire « Seuil utilisé : 0,xx » dans la section Seuil d'alerte"
    assert float(m.group(1).replace(",", ".")) == get_settings().threshold


def test_la_fiche_cite_les_quatre_variables():
    t = texte()
    for f in FEATURES:
        assert f in t
