# Utilise une image Python légère et officielle
FROM python:3.12-slim

# Évite les fichiers .pyc et force l'affichage immédiat des logs dans la console
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Définit le dossier de travail dans le conteneur
WORKDIR /app

# Installe les dépendances d'abord (optimise le cache Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie le code de l'application
COPY . .

# Crée et utilise un utilisateur non-root pour plus de sécurité
RUN adduser --disabled-password --gecos "" appuser && chown -R appuser /app
USER appuser

# Documente le port utilisé par l'application
EXPOSE 8000

#  Lance le serveur FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]