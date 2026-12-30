"""Fixtures partagées : données et modèle dans un dossier temporaire."""
import pytest

from maintai.dataset import make_dataset


@pytest.fixture(scope="session")
def work_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("maintai")
    make_dataset(n=2000, seed=0).to_csv(d / "sensors.csv", index=False)
    return d


@pytest.fixture
def settings_env(work_dir, monkeypatch):
    """Redirige les chemins du projet vers le dossier temporaire."""
    monkeypatch.setenv("MAINTAI_DATA_PATH", str(work_dir / "sensors.csv"))
    monkeypatch.setenv("MAINTAI_MODELS_DIR", str(work_dir / "models"))
    monkeypatch.setenv("MAINTAI_API_KEY", "test-key")
    monkeypatch.setenv("MAINTAI_ADMIN_KEY", "admin-key")
    monkeypatch.setenv("MAINTAI_INDEX_DIR", str(work_dir / "index"))   # pas l'index réel du projet
    monkeypatch.setenv("MAINTAI_LOG_DIR", str(work_dir / "logs"))
    # MLflow aussi dans le dossier temporaire : sa base (mlflow.db) et ses artefacts (mlruns/)
    monkeypatch.chdir(work_dir)
    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{(work_dir / 'mlflow.db').as_posix()}")
    return work_dir


@pytest.fixture
def trained_model(settings_env):
    """Entraîne le modèle une fois, s'il n'existe pas encore."""
    from maintai.train import main

    if not (settings_env / "models" / "model.joblib").exists():
        main()
    return settings_env


@pytest.fixture
def client(trained_model):
    from fastapi.testclient import TestClient

    from maintai.api.main import app

    with TestClient(app) as c:
        yield c
