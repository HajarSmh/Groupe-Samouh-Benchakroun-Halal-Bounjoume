"""Configuration du projet : chemins et paramètres, lus depuis l'environnement."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Contrat d'entrée du modèle : noms et ordre des variables
FEATURES = ["temperature_c", "vibration_mm_s", "load_pct", "runtime_hours"]
TARGET = "failure"
SEED = 42


@dataclass(frozen=True)
class Settings:
    data_path: Path
    models_dir: Path
    threshold: float
    api_key: str | None = None
    admin_key: str | None = None          # TP9 : la clé du rôle admin (réindexer, documents réservés)
    cors_origins: tuple[str, ...] = ()
    log_dir: Path = ROOT / "logs"
    # TP8 : le modèle de langage (Ollama) et les documents
    llm_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:1.5b"
    embed_model: str = "qwen3-embedding:0.6b"
    corpus_dir: Path = ROOT / "corpus"
    index_dir: Path = ROOT / "index"

    @property
    def model_path(self) -> Path:
        return self.models_dir / "model.joblib"

    @property
    def info_path(self) -> Path:
        return self.models_dir / "model_info.json"

    @property
    def metrics_path(self) -> Path:
        return self.models_dir / "metrics.json"

    @property
    def predictions_log(self) -> Path:
        return self.log_dir / "predictions.jsonl"


def get_settings() -> Settings:
    """Lit la configuration à chaque appel, pour que les tests puissent la modifier."""
    return Settings(
        data_path=Path(os.getenv("MAINTAI_DATA_PATH", str(ROOT / "data" / "sensors.csv"))),
        models_dir=Path(os.getenv("MAINTAI_MODELS_DIR", str(ROOT / "models"))),
        threshold=float(os.getenv("MAINTAI_THRESHOLD", "0.15")),   # TP10 : à remplacer par le seuil de l'ADR 009
        api_key=os.getenv("MAINTAI_API_KEY") or None,
        admin_key=os.getenv("MAINTAI_ADMIN_KEY") or None,
        cors_origins=tuple(
            o.strip()
            for o in os.getenv(
                "MAINTAI_CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
            ).split(",")
            if o.strip()
        ),
        log_dir=Path(os.getenv("MAINTAI_LOG_DIR", str(ROOT / "logs"))),
        llm_url=os.getenv("MAINTAI_LLM_URL", "http://localhost:11434"),
        llm_model=os.getenv("MAINTAI_LLM_MODEL", "qwen2.5:1.5b"),
        embed_model=os.getenv("MAINTAI_EMBED_MODEL", "qwen3-embedding:0.6b"),
        corpus_dir=Path(os.getenv("MAINTAI_CORPUS_DIR", str(ROOT / "corpus"))),
        index_dir=Path(os.getenv("MAINTAI_INDEX_DIR", str(ROOT / "index"))),
    )
