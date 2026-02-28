"""
PharmaHR Agent — Gestionnaire de Conversation.

Gère le flux conversationnel, la mémoire multi-tours et la classification
d'intention pour router vers le bon agent spécialisé.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from src.agent.prompt_templates import PROMPT_INTENT_CLASSIFIER, SYSTEM_PROMPT_ORCHESTRATOR
from src.services.llm_service import llm_service
from src.services.database_service import db_service

logger = logging.getLogger(__name__)


class ConversationMessage:
    """Représente un message dans la conversation."""

    def __init__(self, role: str, content: str, timestamp: Optional[datetime] = None):
        self.role = role  # "user" ou "assistant"
        self.content = content
        self.timestamp = timestamp or datetime.now()
        self.metadata: dict = {}


class ConversationManager:
    """
    Gère les sessions de conversation avec mémoire.

    Classifie l'intention utilisateur et route vers l'agent approprié.
    Maintient l'historique de la conversation pour le contexte multi-tours.
    """

    # Mapping intention → description en français
    INTENT_LABELS = {
        "SCHEDULING": "📅 Planification des horaires",
        "LEAVE": "📋 Gestion des congés et absences",
        "COMPLIANCE": "⚖️ Conformité réglementaire",
        "FORECASTING": "📈 Prévision de charge d'activité",
        "COMMUNICATION": "💬 Communication interne",
        "EMPLOYEE_INFO": "👥 Information sur les employés",
        "GENERAL": "ℹ️ Question générale",
    }

    def __init__(self, max_history: int = 20):
        self.history: list[ConversationMessage] = []
        self.max_history = max_history
        self.current_intent: str = "GENERAL"
        logger.info("ConversationManager initialisé (max_history=%d)", max_history)

    def classify_intent(self, user_message: str) -> str:
        """
        Classifie l'intention de l'utilisateur.

        Utilise d'abord des heuristiques par mots-clés, puis le LLM si ambigu.

        Args:
            user_message: Message de l'utilisateur.

        Returns:
            Catégorie d'intention (SCHEDULING, LEAVE, etc.)
        """
        msg_lower = user_message.lower()

        # Heuristiques par mots-clés pour réponse rapide
        keyword_map = {
            "SCHEDULING": [
                "planning", "horaire", "créneau", "shift", "emploi du temps",
                "remplacement", "garde", "planner", "semaine prochaine",
                "qui travaille", "affecter", "disponibilité",
            ],
            "LEAVE": [
                "congé", "absence", "vacance", "maladie", "rtt",
                "arrêt", "maternité", "paternité", "formation",
                "jour de repos", "solde congé", "demande de congé",
            ],
            "COMPLIANCE": [
                "conformité", "réglementation", "loi", "diplôme",
                "certification", "dpc", "conforme", "légal",
                "code du travail", "code de la santé", "ordre des pharmaciens",
            ],
            "FORECASTING": [
                "prévision", "charge", "activité", "flux", "anticipation",
                "pic", "surcharge", "affluence", "grippe", "saison",
                "combien de clients", "fréquentation",
            ],
            "COMMUNICATION": [
                "annonce", "mémo", "message", "réunion", "communiquer",
                "informer", "rédiger", "envoyer", "rappeler à l'équipe",
            ],
            "EMPLOYEE_INFO": [
                "employé", "effectif", "équipe", "profil", "combien",
                "qui est", "liste des", "pharmacien", "préparateur",
                "fiche", "contact",
            ],
        }

        best_match = "GENERAL"
        best_count = 0
        for intent, keywords in keyword_map.items():
            count = sum(1 for kw in keywords if kw in msg_lower)
            if count > best_count:
                best_count = count
                best_match = intent

        if best_count >= 1:
            self.current_intent = best_match
            logger.debug(
                "Intent classifié par mots-clés: %s (matches=%d)",
                best_match,
                best_count,
            )
            return best_match

        # Fallback LLM si aucune heuristique ne matche
        try:
            prompt = PROMPT_INTENT_CLASSIFIER.format(user_message=user_message)
            response = llm_service.invoke(prompt)
            intent = response.strip().upper()
            if intent in self.INTENT_LABELS:
                self.current_intent = intent
                logger.debug("Intent classifié par LLM: %s", intent)
                return intent
        except Exception as e:
            logger.warning("Erreur classification LLM: %s — fallback GENERAL", e)

        self.current_intent = "GENERAL"
        return "GENERAL"

    def add_user_message(self, content: str) -> ConversationMessage:
        """Ajoute un message utilisateur à l'historique."""
        msg = ConversationMessage(role="user", content=content)
        self.history.append(msg)
        self._trim_history()
        return msg

    def add_assistant_message(
        self, content: str, metadata: Optional[dict] = None
    ) -> ConversationMessage:
        """Ajoute une réponse de l'assistant à l'historique."""
        msg = ConversationMessage(role="assistant", content=content)
        if metadata:
            msg.metadata = metadata
        self.history.append(msg)
        self._trim_history()
        return msg

    def get_context_for_prompt(self) -> str:
        """
        Construit le contexte conversationnel pour le prompt LLM.

        Returns:
            Historique formaté pour le prompt.
        """
        if not self.history:
            return "Aucun historique de conversation."

        lines = ["=== HISTORIQUE DE CONVERSATION ==="]
        for msg in self.history[-10:]:  # Derniers 10 messages
            role_label = "Utilisateur" if msg.role == "user" else "Assistant"
            lines.append(f"[{role_label}]: {msg.content}")
        return "\n".join(lines)

    def get_system_prompt(self) -> str:
        """Construit le prompt système avec le contexte de la pharmacie."""
        employees = db_service.get_all_employees()
        return SYSTEM_PROMPT_ORCHESTRATOR.format(
            pharmacy_name=getattr(
                __import__("src.config.settings", fromlist=["settings"]),
                "settings",
            ).pharmacy_name,
            employee_count=len(employees),
        )

    def reset(self) -> None:
        """Réinitialise la conversation."""
        self.history.clear()
        self.current_intent = "GENERAL"
        logger.info("Conversation réinitialisée")

    def _trim_history(self) -> None:
        """Limite la taille de l'historique."""
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]


# Singleton
conversation_manager = ConversationManager()
