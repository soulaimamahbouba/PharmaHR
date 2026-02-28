"""
PharmaHR Agent — Orchestrateur Agent Principal (Core).

Point d'entrée du système multi-agents. Route les requêtes vers les agents
spécialisés et agrège les résultats.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

from src.agent.conversation_manager import conversation_manager
from src.agent.decision_engine import decision_engine
from src.agent.prompt_templates import (
    PROMPT_SCHEDULING_AGENT,
    PROMPT_LEAVE_AGENT,
    PROMPT_COMPLIANCE_AGENT,
    PROMPT_FORECASTING_AGENT,
    PROMPT_COMMUNICATION_AGENT,
)
from src.modules.scheduling import SchedulingModule
from src.modules.leave_management import LeaveManagementModule
from src.modules.compliance import ComplianceModule
from src.modules.forecasting import ForecastingModule
from src.modules.communication import CommunicationModule
from src.services.database_service import db_service
from src.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class PharmaHRAgent:
    """
    Orchestrateur principal du système PharmaHR Agent.

    Route les requêtes utilisateur vers les agents spécialisés :
    - Scheduling (planification)
    - Leave Management (congés)
    - Compliance (conformité)
    - Forecasting (prévisions)
    - Communication (communication interne)
    """

    def __init__(self) -> None:
        self.scheduling = SchedulingModule()
        self.leave_mgmt = LeaveManagementModule()
        self.compliance = ComplianceModule()
        self.forecasting = ForecastingModule()
        self.communication = CommunicationModule()
        logger.info("PharmaHRAgent initialisé avec tous les modules")

    async def process_message(self, user_message: str) -> dict[str, Any]:
        """
        Traite un message utilisateur et retourne une réponse structurée.

        Args:
            user_message: Le message de l'utilisateur.

        Returns:
            Dict avec 'response' (texte), 'intent', 'data' (données structurées),
            'suggestions' (actions suggérées).
        """
        logger.info("Message reçu: %s", user_message[:100])

        # 1. Ajouter le message à l'historique
        conversation_manager.add_user_message(user_message)

        # 2. Classifier l'intention
        intent = conversation_manager.classify_intent(user_message)
        logger.info("Intention classifiée: %s", intent)

        # 3. Router vers l'agent approprié
        try:
            result = await self._route_to_agent(intent, user_message)
        except Exception as e:
            logger.error("Erreur traitement message: %s", e)
            result = {
                "response": (
                    "Je m'excuse, une erreur est survenue lors du traitement "
                    "de votre demande. Pourriez-vous reformuler votre question ?"
                ),
                "intent": intent,
                "data": {},
                "suggestions": ["Reformuler la question", "Voir le tableau de bord"],
            }

        # 4. Ajouter la réponse à l'historique
        conversation_manager.add_assistant_message(
            result["response"],
            metadata={"intent": intent},
        )

        return result

    async def _route_to_agent(
        self, intent: str, user_message: str
    ) -> dict[str, Any]:
        """Route la requête vers l'agent spécialisé."""

        handlers = {
            "SCHEDULING": self._handle_scheduling,
            "LEAVE": self._handle_leave,
            "COMPLIANCE": self._handle_compliance,
            "FORECASTING": self._handle_forecasting,
            "COMMUNICATION": self._handle_communication,
            "EMPLOYEE_INFO": self._handle_employee_info,
            "GENERAL": self._handle_general,
        }

        handler = handlers.get(intent, self._handle_general)
        return await handler(user_message)

    async def _handle_scheduling(self, message: str) -> dict[str, Any]:
        """Gère les requêtes de planification."""
        employees = db_service.get_all_employees()
        today = date.today()

        # Récupérer le planning actuel
        schedules = db_service.get_schedules_for_date(today)

        # Générer une vue du planning
        schedule_summary = self.scheduling.get_daily_summary(today)

        # Utiliser le LLM pour une réponse conversationnelle
        context = (
            f"Planning du jour ({today.strftime('%d/%m/%Y')}):\n{schedule_summary}\n\n"
            f"Nombre d'employés: {len(employees)}\n"
            f"Créneaux aujourd'hui: {len(schedules)}"
        )

        try:
            system_prompt = conversation_manager.get_system_prompt()
            response = llm_service.invoke(
                f"Contexte:\n{context}\n\nQuestion de l'utilisateur: {message}",
                system_message=system_prompt,
            )
        except Exception:
            response = (
                f"📅 **Planning du {today.strftime('%d/%m/%Y')}**\n\n{schedule_summary}\n\n"
                "Utilisez l'onglet Planning pour plus de détails."
            )

        return {
            "response": response,
            "intent": "SCHEDULING",
            "data": {
                "schedule_summary": schedule_summary,
                "shifts_count": len(schedules),
                "date": today.isoformat(),
            },
            "suggestions": [
                "📅 Voir le planning de la semaine",
                "🔄 Générer un nouveau planning",
                "👤 Qui travaille demain ?",
            ],
        }

    async def _handle_leave(self, message: str) -> dict[str, Any]:
        """Gère les requêtes liées aux congés."""
        pending = db_service.get_pending_leave_requests()
        all_requests = db_service.get_all_leave_requests()
        employees = db_service.get_all_employees()

        summary_lines = []
        for lr in pending:
            summary_lines.append(f"  • {lr.summary_fr}")

        pending_summary = "\n".join(summary_lines) if summary_lines else "Aucune demande en attente."

        # Chercher un employé spécifique mentionné dans le message
        message_lower = message.lower()
        matched_employee = None
        for emp in employees:
            if emp.first_name.lower() in message_lower or emp.last_name.lower() in message_lower:
                matched_employee = emp
                break

        # Construire le résumé des soldes
        balance_info = ""
        if matched_employee and matched_employee.leave_balance:
            lb = matched_employee.leave_balance
            balance_info = (
                f"\n\n🏖️ **Soldes de congés de {matched_employee.full_name} :**\n"
                f"  • Congés payés restants : **{lb.conges_payes}** jours\n"
                f"  • RTT restants : **{lb.rtt}** jours\n"
                f"  • Jours maladie pris : **{lb.conges_maladie_pris}** jours\n"
                f"  • Formation restants : **{lb.conges_formation}** jours\n"
                f"  • Exceptionnels restants : **{lb.conges_exceptionnels}** jours"
            )

        try:
            system_prompt = conversation_manager.get_system_prompt()
            context = (
                f"Demandes de congés en attente ({len(pending)}):\n{pending_summary}\n"
                f"Total demandes: {len(all_requests)}"
            )
            if matched_employee and matched_employee.leave_balance:
                lb = matched_employee.leave_balance
                context += (
                    f"\n\nSoldes de {matched_employee.full_name}: "
                    f"CP={lb.conges_payes}j, RTT={lb.rtt}j, "
                    f"Maladie pris={lb.conges_maladie_pris}j, "
                    f"Formation={lb.conges_formation}j"
                )
            response = llm_service.invoke(
                f"Contexte:\n{context}\n\nQuestion: {message}",
                system_message=system_prompt,
            )
        except Exception:
            response = (
                f"📋 **Gestion des congés**\n\n"
                f"**Demandes en attente : {len(pending)}**\n{pending_summary}"
                f"{balance_info}\n\n"
                "Utilisez l'onglet Absences pour traiter les demandes."
            )

        return {
            "response": response,
            "intent": "LEAVE",
            "data": {
                "pending_count": len(pending),
                "total_requests": len(all_requests),
                "pending_requests": [lr.model_dump() for lr in pending],
            },
            "suggestions": [
                "📋 Voir toutes les demandes",
                "✅ Traiter les demandes en attente",
                "📊 Soldes de congés de l'équipe",
            ],
        }

    async def _handle_compliance(self, message: str) -> dict[str, Any]:
        """Gère les requêtes de conformité."""
        report = self.compliance.run_full_check()

        try:
            system_prompt = conversation_manager.get_system_prompt()
            context = (
                f"Rapport de conformité:\n"
                f"Score global: {report.overall_score}/100\n"
                f"Problèmes critiques: {report.critical_issues}\n"
                f"Avertissements: {report.warnings}\n\n"
                f"Détails:\n{report.summary}"
            )
            response = llm_service.invoke(
                f"Contexte:\n{context}\n\nQuestion: {message}",
                system_message=system_prompt,
            )
        except Exception:
            response = (
                f"⚖️ **Rapport de Conformité**\n\n"
                f"**Score global : {report.overall_score}/100**\n"
                f"- ❌ Problèmes critiques : {report.critical_issues}\n"
                f"- ⚠️ Avertissements : {report.warnings}\n"
                f"- ✅ Conformes : {len(report.passed_checks)}\n\n"
                f"{report.summary}"
            )

        return {
            "response": response,
            "intent": "COMPLIANCE",
            "data": {
                "score": report.overall_score,
                "critical": report.critical_issues,
                "warnings": report.warnings,
                "checks": [c.model_dump() for c in report.checks],
            },
            "suggestions": [
                "⚖️ Détail des non-conformités",
                "📋 Plan d'actions correctives",
                "🔍 Vérifier les certifications",
            ],
        }

    async def _handle_forecasting(self, message: str) -> dict[str, Any]:
        """Gère les requêtes de prévision."""
        forecast = self.forecasting.generate_forecast()

        try:
            system_prompt = conversation_manager.get_system_prompt()
            response = llm_service.invoke(
                f"Prévisions: {forecast}\n\nQuestion: {message}",
                system_message=system_prompt,
            )
        except Exception:
            response = self.forecasting.format_forecast_summary(forecast)

        return {
            "response": response,
            "intent": "FORECASTING",
            "data": forecast,
            "suggestions": [
                "📈 Prévisions pour le mois prochain",
                "🦠 Impact saison grippale",
                "👥 Recommandations effectifs",
            ],
        }

    async def _handle_communication(self, message: str) -> dict[str, Any]:
        """Gère les requêtes de communication interne."""
        try:
            system_prompt = conversation_manager.get_system_prompt()
            response = llm_service.invoke(
                f"Rédige une communication interne: {message}",
                system_message=system_prompt,
            )
        except Exception:
            response = self.communication.generate_template(message)

        return {
            "response": response,
            "intent": "COMMUNICATION",
            "data": {},
            "suggestions": [
                "📝 Rédiger une annonce",
                "📧 Envoyer un rappel à l'équipe",
                "📄 Résumé de réunion",
            ],
        }

    async def _handle_employee_info(self, message: str) -> dict[str, Any]:
        """Gère les requêtes sur les employés."""
        employees = db_service.get_all_employees()

        # Construire un résumé de l'effectif
        role_counts: dict[str, int] = {}
        for emp in employees:
            role = emp.role.value
            role_counts[role] = role_counts.get(role, 0) + 1

        summary = f"**Effectif total : {len(employees)} employés**\n"
        for role, count in sorted(role_counts.items()):
            summary += f"  • {role}: {count}\n"

        try:
            system_prompt = conversation_manager.get_system_prompt()
            emp_details = "\n".join(
                f"- {e.full_name} ({e.role.value}, {e.contract_type.value}, {e.weekly_hours}h/sem)"
                for e in employees
            )
            response = llm_service.invoke(
                f"Effectif:\n{emp_details}\n\nQuestion: {message}",
                system_message=system_prompt,
            )
        except Exception:
            response = f"👥 **Équipe de la Pharmacie**\n\n{summary}"

        return {
            "response": response,
            "intent": "EMPLOYEE_INFO",
            "data": {
                "total": len(employees),
                "by_role": role_counts,
            },
            "suggestions": [
                "👥 Liste complète des employés",
                "📋 Certifications à renouveler",
                "📊 Répartition par type de contrat",
            ],
        }

    async def _handle_general(self, message: str) -> dict[str, Any]:
        """Gère les questions générales."""
        try:
            system_prompt = conversation_manager.get_system_prompt()
            response = llm_service.invoke(message, system_message=system_prompt)
        except Exception:
            response = (
                "👋 Bonjour ! Je suis **PharmaHR Agent**, votre assistant RH intelligent.\n\n"
                "Je peux vous aider avec :\n"
                "- 📅 **Planning** — Consulter et optimiser les plannings\n"
                "- 📋 **Congés** — Gérer les demandes d'absence\n"
                "- ⚖️ **Conformité** — Vérifier la conformité réglementaire\n"
                "- 📈 **Prévisions** — Anticiper les pics d'activité\n"
                "- 💬 **Communication** — Rédiger des messages internes\n"
                "- 👥 **Employés** — Consulter les profils de l'équipe\n\n"
                "Comment puis-je vous aider ?"
            )

        return {
            "response": response,
            "intent": "GENERAL",
            "data": {},
            "suggestions": [
                "📅 Voir le planning de la semaine",
                "📋 Demandes de congés en attente",
                "⚖️ État de la conformité",
                "📈 Prévisions d'activité",
            ],
        }


# Singleton
pharma_agent = PharmaHRAgent()
