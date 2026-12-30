"""TP9 · sprint 1 : répondre à partir des documents, avec un faux LLM et un faux embedding."""
import json

import pytest

from maintai.rag.answer import PAS_TROUVE, Reponse, construire_consigne, repondre
from maintai.rag.index import construire_index
from tests.test_llm import faux_llm
from tests.test_rag import faux_embed


@pytest.fixture
def index(tmp_path):
    (tmp_path / "vibration.md").write_text(
        "Au-delà de 15 mm/s de vibration, la machine doit être arrêtée dans l'heure.", encoding="utf-8")
    (tmp_path / "dechets.md").write_text("Les chiffons pleins d'huile vont dans le fût rouge.", encoding="utf-8")
    (tmp_path / "prix.md").write_text(
        "<!-- acces: admin -->\nLe roulement 6205 coûte 38 dirhams.", encoding="utf-8")
    return construire_index(tmp_path, faux_embed)


def reponse(texte: str, *sources: str) -> str:
    return json.dumps({"reponse": texte, "sources": list(sources)}, ensure_ascii=False)


QUESTION = "que faire si la vibration dépasse 15 mm/s ?"


def test_la_consigne_contient_les_regles_les_documents_balises_et_la_question(index):
    consigne = construire_consigne(QUESTION, [{"source": "vibration.md", "texte": "arrêtée dans l'heure"}])
    assert consigne.index("Règles") < consigne.index("<document") < consigne.index(QUESTION)
    assert '<document source="vibration.md">\narrêtée dans l\'heure\n</document>' in consigne


def test_une_bonne_reponse_garde_ses_sources(index):
    llm = faux_llm(reponse("L'arrêter dans l'heure.", "vibration.md"))
    rep = repondre(QUESTION, index, faux_embed, llm, k=1)
    assert rep == Reponse(reponse="L'arrêter dans l'heure.", sources=["vibration.md"])
    assert "arrêtée dans l'heure" in llm.consignes[0]          # le LLM a bien reçu le morceau trouvé


def test_une_source_inventee_est_retiree(index):
    llm = faux_llm(reponse("L'arrêter dans l'heure.", "vibration.md", "norme_iso_10816.md", "vibration.md"))
    assert repondre(QUESTION, index, faux_embed, llm, k=1).sources == ["vibration.md"]


def test_une_reponse_sans_source_verifiable_n_est_pas_rendue(index):
    llm = faux_llm(reponse("Toutes les machines peuvent tourner sans entretien.", "inconnu.md"))
    assert repondre(QUESTION, index, faux_embed, llm, k=1).reponse == PAS_TROUVE


def test_le_llm_peut_dire_qu_il_ne_trouve_pas(index):
    rep = repondre(QUESTION, index, faux_embed, faux_llm(reponse(PAS_TROUVE)), k=1)
    assert rep == Reponse(reponse=PAS_TROUVE, sources=[])


def test_une_question_sans_rapport_ne_derange_pas_le_llm(index):
    llm = faux_llm()                                            # aucun appel prévu : un appel échouerait
    rep = repondre("capitale maroc", index, faux_embed, llm)
    assert rep.reponse == PAS_TROUVE
    assert llm.consignes == []


def test_un_json_invalide_donne_pas_trouve(index):
    rep = repondre(QUESTION, index, faux_embed, faux_llm("Voici la réponse : arrêter la machine."), k=1)
    assert rep.reponse == PAS_TROUVE


def test_sources_est_obligatoire_dans_le_schema():
    # Mesuré : avec sources = [] par défaut, qwen2.5:1.5b ne remplit jamais le champ
    assert Reponse.model_json_schema()["required"] == ["reponse", "sources"]
