# ─────────────────────────────────────────────────────────────────────────────
#  PharmaHR Agent — Dockerfile
#  Image multi-stage pour production & développement
# ─────────────────────────────────────────────────────────────────────────────
FROM python:3.11-slim AS base

# Métadonnées
LABEL maintainer="PharmaHR Team"
LABEL description="PharmaHR Agent — Assistant RH Intelligent pour Pharmacies"
LABEL version="1.0.0"

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Répertoire de travail
WORKDIR /app

# ─────────────── Stage : Dépendances ────────────────────
FROM base AS dependencies

# Installer les dépendances système
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ─────────────── Stage : Application ────────────────────
FROM dependencies AS app

# Copier le code source
COPY . .

# Créer les répertoires nécessaires
RUN mkdir -p logs data

# Exposer les ports
# 8000 = FastAPI API
# 8501 = Streamlit UI
EXPOSE 8000 8501

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ─────────────── Point d'entrée par défaut (API) ────────
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
