"""Surveillance de l'API : journal des requêtes, compteurs et journal des prédictions.

Trois niveaux à surveiller :
  1. le service    : répond-il ?                    -> GET /health
  2. les requêtes  : codes, durées, erreurs          -> le journal (docker logs) et GET /stats
  3. le modèle     : les entrées changent-elles ?    -> logs/predictions.jsonl, puis python -m maintai.drift
"""
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger("maintai")
if not logger.handlers:
    # Une ligne par requête sur la sortie standard : docker logs la récupère
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class RequestStats:
    """Compteurs en mémoire depuis le démarrage de l'API (remis à zéro au redémarrage)."""

    def __init__(self) -> None:
        self.requests = 0
        self.errors = 0              # réponses 5xx : une panne de notre côté
        self.total_ms = 0.0
        self.by_status: dict[int, int] = {}

    def record(self, status_code: int, ms: float) -> None:
        self.requests += 1
        self.total_ms += ms
        self.by_status[status_code] = self.by_status.get(status_code, 0) + 1
        if status_code >= 500:
            self.errors += 1

    def summary(self) -> dict:
        return {
            "requests": self.requests,
            "errors": self.errors,
            "mean_latency_ms": round(self.total_ms / self.requests, 1) if self.requests else 0.0,
            "by_status": {str(k): v for k, v in sorted(self.by_status.items())},
        }


def log_prediction(path: Path, reading: dict, result: dict) -> None:
    """Ajoute une ligne JSON par prédiction : l'entrée reçue et la réponse du modèle."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = {
        "time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **reading,
        "failure_probability": result["failure_probability"],
        "alert": result["alert"],
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
