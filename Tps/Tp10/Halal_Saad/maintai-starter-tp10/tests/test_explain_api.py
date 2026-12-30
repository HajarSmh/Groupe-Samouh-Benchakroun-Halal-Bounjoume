"""TP10 · sprint 2 : la route /v1/explain."""
HEADERS = {"X-API-Key": "test-key"}
RELEVE = {"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}


def test_explain_rend_les_contributions(client):
    r = client.post("/v1/explain", json=RELEVE, headers=HEADERS)
    assert r.status_code == 200
    body = r.json()
    assert set(body["contributions"]) == set(RELEVE)
    assert next(iter(body["contributions"])) == "vibration_mm_s"


def test_explain_et_predict_donnent_la_meme_probabilite(client):
    p = client.post("/v1/predict", json=RELEVE, headers=HEADERS).json()["failure_probability"]
    e = client.post("/v1/explain", json=RELEVE, headers=HEADERS).json()["probabilite"]
    assert abs(p - e) < 1e-3


def test_explain_demande_une_cle(client):
    assert client.post("/v1/explain", json=RELEVE).status_code == 401


def test_explain_refuse_une_valeur_hors_bornes(client):
    r = client.post("/v1/explain", json={**RELEVE, "vibration_mm_s": 99}, headers=HEADERS)
    assert r.status_code == 422
