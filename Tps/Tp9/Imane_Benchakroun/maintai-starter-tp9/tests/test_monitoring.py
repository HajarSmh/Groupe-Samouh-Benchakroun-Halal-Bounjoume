"""Tests de la surveillance : journal des requêtes, compteurs, journal des prédictions, dérive."""
import json
import logging

from maintai.dataset import make_dataset
from maintai.drift import drift_report, mean_shift
from maintai.drift import main as drift_main

READING = {"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}
KEY = {"X-API-Key": "test-key"}


def test_each_request_is_logged_with_its_status_and_duration(client, caplog):
    with caplog.at_level(logging.INFO, logger="maintai"):
        client.get("/health")
    line = next(r.getMessage() for r in caplog.records if r.name == "maintai")
    assert line.startswith("GET /health 200 ") and line.endswith(" ms")


def test_stats_count_requests_and_server_errors(client):
    before = client.get("/stats").json()
    client.get("/health")
    client.post("/v1/predict", json=READING)            # 401 : erreur du client, pas du serveur
    after = client.get("/stats").json()
    assert after["requests"] == before["requests"] + 3  # le premier /stats compte aussi
    assert after["errors"] == before["errors"]
    assert after["by_status"]["401"] >= 1


def test_each_prediction_is_written_to_the_log(client, settings_env):
    log = settings_env / "logs" / "predictions.jsonl"
    n = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0
    r = client.post("/v1/predict", json=READING, headers=KEY)
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == n + 1
    last = json.loads(lines[-1])
    assert last["temperature_c"] == 72.5
    assert last["failure_probability"] == r.json()["failure_probability"]


def test_mean_shift_is_zero_on_the_same_data():
    df = make_dataset(1000, seed=0)
    assert mean_shift(df.temperature_c, df.temperature_c) == 0


def test_hotter_machines_drift_on_temperature_only():
    reference = make_dataset(5000, seed=0)
    current = make_dataset(200, seed=1)
    current["temperature_c"] += 15                      # 1,5 écart-type (σ = 10 °C)
    report = drift_report(reference, current)
    assert report["temperature_c"]["drift"]
    assert not any(r["drift"] for f, r in report.items() if f != "temperature_c")


def test_drift_command_exit_code(settings_env, capsys):
    log = settings_env / "logs" / "predictions.jsonl"
    log.parent.mkdir(exist_ok=True)
    normal = make_dataset(100, seed=1)
    log.write_text(normal.to_json(orient="records", lines=True), encoding="utf-8")
    assert drift_main() == 0
    normal["temperature_c"] += 15
    log.write_text(normal.to_json(orient="records", lines=True), encoding="utf-8")
    assert drift_main() == 1
    assert "DÉRIVE" in capsys.readouterr().out
    log.unlink()
