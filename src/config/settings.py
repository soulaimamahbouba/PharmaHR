"""
PharmaHR Agent — Configuration centralisée.

Gère toutes les variables d'environnement et paramètres de l'application.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict

# Racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Configuration globale de l'application PharmaHR Agent."""

    # --- LLM ---
    llm_provider: Literal["openai", "anthropic"] = Field(
        default="openai", description="Fournisseur LLM"
    )
    llm_model: str = Field(default="gpt-4o", description="Modèle LLM à utiliser")
    llm_temperature: float = Field(default=0.3, description="Température du LLM")
    llm_max_tokens: int = Field(default=4096, description="Tokens max par réponse")

    # --- API Keys ---
    openai_api_key: str = Field(default="", description="Clé API OpenAI")
    anthropic_api_key: str = Field(default="", description="Clé API Anthropic")

    # --- Database ---
    database_url: str = Field(
        default=f"sqlite:///{BASE_DIR / 'data' / 'pharma_hr.db'}",
        description="URL de connexion à la base de données",
    )

    # --- Application ---
    app_name: str = Field(default="PharmaHR Agent", description="Nom de l'application")
    pharmacy_name: str = Field(
        default="Pharmacie Centrale", description="Nom de la pharmacie"
    )
    pharmacy_address: str = Field(
        default="12 Rue de la Santé, 75014 Paris",
        description="Adresse de la pharmacie",
    )
    log_level: str = Field(default="INFO", description="Niveau de log")
    secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        description="Clé secrète de l'application",
    )

    # --- API Server ---
    api_host: str = Field(default="0.0.0.0", description="Hôte de l'API")
    api_port: int = Field(default=8000, description="Port de l'API")

    # --- Streamlit ---
    streamlit_port: int = Field(default=8501, description="Port Streamlit")

    # --- Decision Engine Weights ---
    weight_legal_compliance: float = Field(
        default=0.35, description="Poids de la conformité légale"
    )
    weight_operational_need: float = Field(
        default=0.30, description="Poids du besoin opérationnel"
    )
    weight_employee_preference: float = Field(
        default=0.20, description="Poids des préférences employé"
    )
    weight_fairness: float = Field(
        default=0.15, description="Poids de l'équité"
    )

    # --- Pharmacy Constraints ---
    max_weekly_hours_cdi: int = Field(
        default=35, description="Heures max hebdo CDI"
    )
    max_weekly_hours_extended: int = Field(
        default=44, description="Heures max hebdo étendues (dérogation)"
    )
    min_rest_hours_between_shifts: int = Field(
        default=11, description="Heures de repos minimum entre deux postes"
    )
    min_pharmacists_on_site: int = Field(
        default=1,
        description="Nombre minimum de pharmaciens présents en permanence",
    )

    model_config = ConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


# Singleton de configuration
settings = Settings()
