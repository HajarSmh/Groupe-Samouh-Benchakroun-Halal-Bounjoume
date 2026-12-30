"""Schémas d'entrée et de sortie de l'API, validés par Pydantic."""
from pydantic import BaseModel, ConfigDict, Field


class SensorReading(BaseModel):
    """Un relevé de capteurs pour une machine."""

    model_config = ConfigDict(
        extra="forbid",  # refuse les champs inconnus
        json_schema_extra={
            "examples": [
                {"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}
            ]
        },
    )

    temperature_c: float = Field(ge=-40, le=150, description="Température du moteur (°C)")
    vibration_mm_s: float = Field(ge=0, le=50, description="Vitesse de vibration (mm/s)")
    load_pct: float = Field(ge=0, le=100, description="Charge (% de la capacité nominale)")
    runtime_hours: float = Field(ge=0, le=100_000, description="Heures de fonctionnement cumulées")


class PredictionOut(BaseModel):
    failure_probability: float = Field(description="Probabilité estimée de panne, entre 0 et 1")
    alert: bool = Field(description="Vrai si la probabilité atteint le seuil")
    threshold: float
    model_version: str


class HealthOut(BaseModel):
    status: str
    model_loaded: bool


# TP9 : les textes envoyés au LLM sont bornés, comme les relevés de capteurs
class QuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=500, description="La question du technicien")


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=3, max_length=1000, description="Le message du technicien")


class ExplicationOut(BaseModel):
    """TP10 : pourquoi le modèle donne cette probabilité (valeurs SHAP exactes, sur l'échelle du logit)."""

    probabilite: float = Field(description="Probabilité de panne, la même que /v1/predict")
    base: float = Field(description="Le logit d'un relevé moyen")
    contributions: dict[str, float] = Field(description="Ce que chaque variable ajoute au logit, de la plus forte à la plus faible")
