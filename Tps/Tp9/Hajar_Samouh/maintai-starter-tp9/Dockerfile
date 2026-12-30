# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.7.0 .

# 1. Une image de départ : Linux + Python 3.11, la même version que sur nos PC
FROM python:3.11-slim

# 2. Le dossier de travail dans l'image
WORKDIR /app

# 3. Les bibliothèques d'abord : cette étape reste en cache tant que requirements-docker.txt ne change pas
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# 4. Le code ensuite (il change plus souvent)
COPY maintai ./maintai
COPY ui ./ui

# 5. Où l'API cherche le modèle et les données, et où elle écrit son journal : des dossiers montés au lancement
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv \
    MAINTAI_LOG_DIR=/app/logs \
    MAINTAI_CORPUS_DIR=/app/corpus \
    MAINTAI_INDEX_DIR=/app/index

# 6. Le port de l'API, et la commande lancée par défaut
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
