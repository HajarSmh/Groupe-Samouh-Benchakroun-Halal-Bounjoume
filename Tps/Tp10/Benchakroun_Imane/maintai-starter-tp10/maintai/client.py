"""Client Python de l'API MaintAI : ce que fetch faisait dans la page web (TP2), en Python.

Usage :
    from maintai.client import MaintaiClient
    api = MaintaiClient("http://localhost:8000", api_key="demo123")
    api.predict({"temperature_c": 72, "vibration_mm_s": 6, "load_pct": 85, "runtime_hours": 15000})
"""
import httpx


class APIError(Exception):
    """L'API a répondu, mais pas 200 : on garde le code et le message."""

    def __init__(self, status_code: int, detail):
        super().__init__(f"Erreur {status_code} : {detail}")
        self.status_code = status_code
        self.detail = detail


class MaintaiClient:
    def __init__(self, url: str = "http://localhost:8000", api_key: str | None = None,
                 http: httpx.Client | None = None):
        # Les tests passent leur TestClient dans http : même code, sans serveur
        self.http = http or httpx.Client(base_url=url, timeout=120.0)   # TP9 : un LLM sur CPU répond en 5 à 45 s
        self.api_key = api_key

    def health(self) -> dict:
        r = self.http.get("/health")
        r.raise_for_status()
        return r.json()

    def _post(self, chemin: str, corps: dict) -> dict:
        """Envoie un POST avec la clé ; lève APIError si l'API refuse, httpx.HTTPError si elle est injoignable."""
        headers = {"X-API-Key": self.api_key} if self.api_key else {}
        r = self.http.post(chemin, json=corps, headers=headers)
        if r.status_code != 200:
            raise APIError(r.status_code, r.json().get("detail"))
        return r.json()

    def predict(self, reading: dict) -> dict:
        return self._post("/v1/predict", reading)

    def question(self, question: str) -> dict:
        """TP9 : {"reponse": ..., "sources": [...]}"""
        return self._post("/v1/question", {"question": question})

    def incident(self, message: str) -> dict:
        """TP9 : {"machine": ..., "symptome": ..., "urgence": ..., "temperature_c": ...}"""
        return self._post("/v1/incident", {"message": message})
