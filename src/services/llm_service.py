"""
PharmaHR Agent — Service LLM.

Couche d'abstraction pour l'appel aux modèles de langage (OpenAI / Anthropic).
Fournit une interface unifiée quel que soit le provider.
"""

from __future__ import annotations

import logging
from typing import Optional

from src.config.settings import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Service centralisé d'accès aux LLM."""

    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.model = settings.llm_model
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens
        self._client = None
        logger.info(
            "LLMService initialisé — provider=%s, model=%s",
            self.provider,
            self.model,
        )

    def _get_client(self):
        """Initialise le client LLM à la demande (lazy loading)."""
        if self._client is not None:
            return self._client

        try:
            if self.provider == "openai":
                from langchain_openai import ChatOpenAI

                self._client = ChatOpenAI(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    openai_api_key=settings.openai_api_key,
                )
            elif self.provider == "anthropic":
                from langchain_anthropic import ChatAnthropic

                self._client = ChatAnthropic(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    anthropic_api_key=settings.anthropic_api_key,
                )
            else:
                raise ValueError(f"Provider LLM non supporté: {self.provider}")
        except ImportError as e:
            logger.error("Dépendance LLM manquante: %s", e)
            raise
        except Exception as e:
            logger.error("Erreur initialisation LLM: %s", e)
            raise

        return self._client

    def invoke(self, prompt: str, system_message: Optional[str] = None) -> str:
        """
        Envoie un prompt au LLM et retourne la réponse texte.

        Args:
            prompt: Le message utilisateur.
            system_message: Message système optionnel.

        Returns:
            Texte de la réponse du LLM.
        """
        try:
            client = self._get_client()
            messages = []
            if system_message:
                from langchain_core.messages import SystemMessage, HumanMessage

                messages.append(SystemMessage(content=system_message))
                messages.append(HumanMessage(content=prompt))
            else:
                from langchain_core.messages import HumanMessage

                messages.append(HumanMessage(content=prompt))

            response = client.invoke(messages)
            logger.debug("LLM réponse reçue — %d caractères", len(response.content))
            return response.content
        except Exception as e:
            logger.error("Erreur appel LLM: %s", e)
            raise RuntimeError(f"LLM indisponible: {e}") from e

    def invoke_structured(
        self,
        prompt: str,
        system_message: Optional[str] = None,
    ) -> str:
        """
        Appel LLM avec réponse structurée attendue (JSON).

        Args:
            prompt: Le message utilisateur.
            system_message: Message système optionnel.

        Returns:
            Texte de la réponse (idéalement JSON).
        """
        json_instruction = (
            "\n\nRéponds UNIQUEMENT en JSON valide, sans markdown, "
            "sans commentaires, sans texte avant ou après le JSON."
        )
        return self.invoke(prompt + json_instruction, system_message)

    def _fallback_response(self, prompt: str) -> str:
        """
        Réponse de substitution quand le LLM n'est pas disponible.
        Utilise des règles simples basées sur le contenu du prompt.
        """
        logger.warning("Utilisation de la réponse de substitution (fallback)")
        prompt_lower = prompt.lower()

        if any(w in prompt_lower for w in ["planning", "schedule", "horaire"]):
            return (
                "Je ne peux pas contacter le service d'IA pour le moment. "
                "Voici une suggestion basée sur les règles prédéfinies : "
                "assurez-vous qu'au moins un pharmacien est présent pendant "
                "toutes les heures d'ouverture et que les heures de travail "
                "ne dépassent pas 35h/semaine par employé."
            )
        elif any(w in prompt_lower for w in ["congé", "absence", "leave"]):
            return (
                "Le service d'IA est temporairement indisponible. "
                "Pour traiter cette demande de congé, vérifiez le solde "
                "de congés de l'employé et assurez-vous que son absence "
                "ne crée pas de sous-effectif, notamment en pharmaciens."
            )
        elif any(w in prompt_lower for w in ["conformité", "compliance", "réglementation"]):
            return (
                "Service IA indisponible. Rappel des points clés de conformité : "
                "1) Présence pharmacien obligatoire, "
                "2) Max 35h/semaine (44h dérogation), "
                "3) 11h repos entre deux postes, "
                "4) DPC à jour pour tous les professionnels de santé."
            )
        else:
            return (
                "Le service d'intelligence artificielle est temporairement "
                "indisponible. Veuillez réessayer dans quelques instants ou "
                "consulter directement les données dans les onglets du tableau de bord."
            )


# Singleton
llm_service = LLMService()
