# Image de l'API VéloCité : même Python et même système pour tout le monde.
FROM python:3.12-slim

# Pas de .pyc, logs affichés tout de suite
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dépendances d'abord (versions épinglées) : cette couche reste en cache
# tant que requirements.txt ne change pas.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code, données brutes et paramètres
COPY . .

# Le modèle n'est pas versionné (models/ est ignoré par Git) : on relance la chaîne
# pendant le build. Elle vérifie le md5 des données, utilise les graines de params.yaml
# et s'arrête si le modèle est sous les seuils.
RUN ./run.sh

# On ne tourne pas en root
RUN useradd --create-home velocite && chown -R velocite /app
USER velocite

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
