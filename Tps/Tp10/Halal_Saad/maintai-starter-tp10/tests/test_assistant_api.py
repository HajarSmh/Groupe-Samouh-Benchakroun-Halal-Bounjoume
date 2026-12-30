"""TP9 · sprint 2 : /v1/question, /v1/incident et /v1/reindex, avec des faux modèles."""
import json

import pytest

from maintai.api.main import app, get_embed, get_llm_incident, get_llm_reponse, state
from maintai.rag.index import construire_index
from tests.test_llm import VALIDE, faux_llm
from tests.test_rag import faux_embed

TECH = {"X-API-Key": "test-key"}
ADMIN = {"X-API-Key": "admin-key"}


@pytest.fixture
def api(client, tmp_path, monkeypatch):
    """Le client de test, avec un petit index et des faux modèles à la place d'Ollama."""
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "vibration.md").write_text("Au-delà de 15 mm/s, arrêter la machine dans l'heure.", encoding="utf-8")
    (corpus / "prix.md").write_text("<!-- acces: admin -->\nLe roulement 6205 coûte 38 dirhams.",
                                    encoding="utf-8")
    monkeypatch.setenv("MAINTAI_CORPUS_DIR", str(corpus))
    monkeypatch.setenv("MAINTAI_INDEX_DIR", str(tmp_path / "index"))
    state["index"] = construire_index(corpus, faux_embed)
    app.dependency_overrides[get_embed] = lambda: faux_embed
    yield client
    app.dependency_overrides.clear()


def repond(*textes):
    llm = faux_llm(*textes)
    app.dependency_overrides[get_llm_reponse] = lambda: llm
    return llm


def test_question_rend_la_reponse_et_ses_sources(api):
    repond(json.dumps({"reponse": "L'arrêter dans l'heure.", "sources": ["vibration.md"]}))
    r = api.post("/v1/question", json={"question": "vibration au-delà de 15 mm/s ?"}, headers=TECH)
    assert r.status_code == 200
    assert r.json() == {"reponse": "L'arrêter dans l'heure.", "sources": ["vibration.md"]}


def test_question_sans_cle_est_refusee(api):
    assert api.post("/v1/question", json={"question": "vibration ?"}).status_code == 401


@pytest.mark.parametrize("texte", ["", "x" * 501])
def test_une_question_vide_ou_trop_longue_est_refusee_avant_le_llm(api, texte):
    llm = repond()
    assert api.post("/v1/question", json={"question": texte}, headers=TECH).status_code == 422
    assert llm.consignes == []


def test_le_role_vient_de_la_cle(api):
    llm_tech = repond(json.dumps({"reponse": "Je ne sais pas.", "sources": []}))
    api.post("/v1/question", json={"question": "prix du roulement 6205"}, headers=TECH)
    llm_admin = repond(json.dumps({"reponse": "38 dirhams.", "sources": ["prix.md"]}))
    r = api.post("/v1/question", json={"question": "prix du roulement 6205"}, headers=ADMIN)
    assert all("38 dirhams" not in c for c in llm_tech.consignes)
    assert "38 dirhams" in llm_admin.consignes[0]
    assert r.json()["sources"] == ["prix.md"]


def test_sans_index_la_question_rend_503(api):
    state["index"] = None
    r = api.post("/v1/question", json={"question": "vibration ?"}, headers=TECH)
    assert r.status_code == 503
    assert "maintai.rag.index" in r.json()["detail"]


def test_incident_rend_un_incident_verifie(api):
    app.dependency_overrides[get_llm_incident] = lambda: faux_llm(VALIDE)
    r = api.post("/v1/incident", json={"message": "la presse 3 chauffe, 85 °C"}, headers=TECH)
    assert r.status_code == 200
    assert r.json()["symptome"] == "surchauffe"


def test_un_incident_illisible_rend_502(api):
    app.dependency_overrides[get_llm_incident] = lambda: faux_llm("pas du json", "toujours pas")
    r = api.post("/v1/incident", json={"message": "la presse 3 chauffe"}, headers=TECH)
    assert r.status_code == 502


def test_reindex_est_reserve_a_l_admin(api):
    assert api.post("/v1/reindex", headers=TECH).status_code == 403
    r = api.post("/v1/reindex", headers=ADMIN)
    assert r.status_code == 200
    assert r.json() == {"morceaux": 2, "phrases_retirees": []}


def test_la_cle_admin_ouvre_aussi_la_prediction(api):
    releve = {"temperature_c": 60.0, "vibration_mm_s": 2.0, "load_pct": 50.0, "runtime_hours": 5000}
    assert api.post("/v1/predict", json=releve, headers=ADMIN).status_code == 200
