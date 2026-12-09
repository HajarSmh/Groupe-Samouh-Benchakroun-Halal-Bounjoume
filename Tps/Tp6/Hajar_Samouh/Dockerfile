# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.4.0 .

# 1. Image de départ : Linux + Python 3.11 (même version que sur nos PC), en version « slim »
FROM python:3.11-slim

# 2. Dossier de travail dans l'image
WORKDIR /app

# 3. Les bibliothèques d'abord (étape lente, mise en cache tant que la liste ne change pas)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# 4. Le code ensuite (change souvent, donc en dernier)
COPY maintai ./maintai
COPY ui ./ui

# 5. Où l'application cherche le modèle et les données (fournis au lancement par des volumes)
ENV MAINTAI_MODELS_DIR=/app/models
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv

# 6. Port de l'API dans le conteneur, et commande de démarrage :
#    --host 0.0.0.0 = écouter sur toutes les interfaces (127.0.0.1 serait invisible depuis le PC)
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]