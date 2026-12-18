
FROM python:3.12-slim

# Installation de uv
RUN pip install --no-cache-dir uv

# Dossier de travail
WORKDIR /app

# Installation des dépendances Python
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

# Copie de notre API
COPY main.py .

# Port de FastAPI
EXPOSE 8001

# Démarrage du serveur
CMD ["uv", "run", "--no-sync", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
