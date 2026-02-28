"""
PharmaHR Agent — Module Communication.

Génère des templates de communication internes et externes
pour la pharmacie (annonces, plannings, convocations, etc.).
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Optional

from src.models.employee import Employee, EmployeeRole
from src.services.database_service import db_service

logger = logging.getLogger(__name__)


class CommunicationModule:
    """
    Agent de communication RH.

    Génère des courriers, des annonces et des templates de communication
    prêts à envoyer par email ou afficher en pharmacie.
    """

    PHARMACY_NAME = "Pharmacie PharmaHR"
    PHARMACY_ADDRESS = "12 Rue de la Santé, 75013 Paris"

    def __init__(self) -> None:
        logger.info("CommunicationModule initialisé")

    def generate_schedule_notification(
        self,
        employee: Employee,
        week_start: date,
        shifts: list[dict],
    ) -> str:
        """
        Génère une notification de planning individuelle.

        Args:
            employee: L'employé concerné.
            week_start: Date de début de semaine.
            shifts: Liste des créneaux de la semaine.

        Returns:
            Le texte de la notification.
        """
        lines = [
            f"📅 **Planning de la semaine du {week_start.strftime('%d/%m/%Y')}**",
            f"Bonjour {employee.first_name},\n",
            "Voici votre planning pour la semaine à venir :\n",
        ]

        if not shifts:
            lines.append("_Aucun créneau planifié cette semaine._\n")
        else:
            total_hours = 0
            for shift in shifts:
                day = shift.get("day", "")
                start = shift.get("start_time", "")
                end = shift.get("end_time", "")
                hours = shift.get("duration_hours", 0)
                total_hours += hours
                lines.append(f"  • **{day}** : {start} – {end} ({hours:.1f}h)")

            lines.append(f"\n**Total : {total_hours:.1f}h**")

        lines.extend([
            "\n---",
            f"_Toute modification doit être signalée au responsable avant le "
            f"{(week_start - __import__('datetime').timedelta(days=2)).strftime('%d/%m/%Y')}._",
            f"\nCordialement,\nL'équipe RH — {self.PHARMACY_NAME}",
        ])

        return "\n".join(lines)

    def generate_leave_decision_notification(
        self,
        employee: Employee,
        leave_type: str,
        start_date: date,
        end_date: date,
        approved: bool,
        reason: str = "",
    ) -> str:
        """
        Génère la notification de décision de congé.

        Args:
            employee: L'employé concerné.
            leave_type: Type de congé.
            start_date: Date de début.
            end_date: Date de fin.
            approved: True si approuvé, False si refusé.
            reason: Motif de la décision.

        Returns:
            Le texte de la notification.
        """
        status_emoji = "✅" if approved else "❌"
        status_text = "APPROUVÉE" if approved else "REFUSÉE"

        lines = [
            f"{status_emoji} **Demande de congé {status_text}**\n",
            f"Bonjour {employee.first_name},\n",
            f"Votre demande de **{leave_type}** a été **{status_text.lower()}**.\n",
            f"**Détails :**",
            f"  • Type : {leave_type}",
            f"  • Du : {start_date.strftime('%d/%m/%Y')}",
            f"  • Au : {end_date.strftime('%d/%m/%Y')}",
            f"  • Durée : {(end_date - start_date).days + 1} jour(s)",
        ]

        if reason:
            lines.append(f"\n**Motif :** {reason}")

        if approved:
            lines.extend([
                "\nVotre planning a été mis à jour en conséquence.",
                "Pensez à transmettre vos dossiers en cours à un collègue avant votre départ.",
            ])
        else:
            lines.extend([
                "\nVous pouvez soumettre une nouvelle demande pour des dates différentes,",
                "ou contacter le responsable RH pour discuter d'alternatives.",
            ])

        lines.extend([
            "\n---",
            f"Cordialement,\nL'équipe RH — {self.PHARMACY_NAME}",
        ])

        return "\n".join(lines)

    def generate_team_announcement(
        self,
        title: str,
        content: str,
        priority: str = "normal",
        target_roles: Optional[list[EmployeeRole]] = None,
    ) -> str:
        """
        Génère une annonce d'équipe.

        Args:
            title: Titre de l'annonce.
            content: Contenu de l'annonce.
            priority: Priorité (normal, important, urgent).
            target_roles: Rôles ciblés (None = tous).

        Returns:
            Le texte de l'annonce.
        """
        priority_icons = {
            "normal": "📢",
            "important": "⚠️",
            "urgent": "🚨",
        }
        icon = priority_icons.get(priority, "📢")

        lines = [
            f"{icon} **ANNONCE {'URGENTE ' if priority == 'urgent' else ''}— {title}**",
            f"_Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}_\n",
        ]

        if target_roles:
            roles_str = ", ".join(r.value.replace("_", " ").title() for r in target_roles)
            lines.append(f"_Destinataires : {roles_str}_\n")

        lines.append(content)

        lines.extend([
            "\n---",
            f"_Direction — {self.PHARMACY_NAME}_",
        ])

        return "\n".join(lines)

    def generate_compliance_alert(
        self,
        employee: Employee,
        alert_type: str,
        details: str,
        deadline: Optional[date] = None,
    ) -> str:
        """
        Génère une alerte de conformité individuelle.

        Args:
            employee: L'employé concerné.
            alert_type: Type d'alerte.
            details: Détails de l'alerte.
            deadline: Date limite d'action.

        Returns:
            Le texte de l'alerte.
        """
        lines = [
            f"⚠️ **Alerte de Conformité — {alert_type}**\n",
            f"Bonjour {employee.first_name},\n",
            details,
        ]

        if deadline:
            days_left = (deadline - date.today()).days
            urgency = "🔴 URGENT" if days_left <= 7 else "🟡 À prévoir" if days_left <= 30 else "🟢 Planifié"
            lines.extend([
                f"\n**Date limite : {deadline.strftime('%d/%m/%Y')}** ({urgency} — {days_left} jours restants)",
            ])

        lines.extend([
            "\nMerci de prendre les dispositions nécessaires dans les meilleurs délais.",
            "\n---",
            f"Service Conformité — {self.PHARMACY_NAME}",
        ])

        return "\n".join(lines)

    def generate_dpc_reminder(self, employee: Employee, certification_name: str, expiry_date: date) -> str:
        """Génère un rappel de renouvellement DPC."""
        days_left = (expiry_date - date.today()).days

        lines = [
            "📋 **Rappel — Renouvellement de Certification DPC**\n",
            f"Bonjour {employee.first_name},\n",
            f"Votre certification **\"{certification_name}\"** expire le "
            f"**{expiry_date.strftime('%d/%m/%Y')}** (dans {days_left} jours).\n",
            "**Actions recommandées :**",
            "  1. Consulter le catalogue de formations sur [www.agencedpc.fr](https://www.agencedpc.fr)",
            "  2. Choisir une formation en lien avec votre pratique",
            "  3. S'inscrire et transmettre la confirmation au service RH",
            "  4. Prévoir les dates de formation dans le planning\n",
            "Le DPC est une obligation légale pour tout professionnel de santé "
            "(Art. R4021-1 du Code de la Santé Publique).",
            "\n---",
            f"Service Formation — {self.PHARMACY_NAME}",
        ]

        return "\n".join(lines)

    def generate_weekly_team_digest(self, week_start: date) -> str:
        """
        Génère le récapitulatif hebdomadaire pour l'équipe.

        Args:
            week_start: Date du lundi de la semaine.

        Returns:
            Le texte du digest.
        """
        employees = db_service.get_all_employees()
        leaves = db_service.get_all_leave_requests()

        # Absences de la semaine
        week_end = week_start + __import__("datetime").timedelta(days=6)
        current_leaves = [
            lr for lr in leaves
            if lr.status.value == "approved"
            and lr.start_date <= week_end
            and lr.end_date >= week_start
        ]

        lines = [
            f"📰 **Digest Hebdomadaire — Semaine du {week_start.strftime('%d/%m/%Y')}**",
            f"_{self.PHARMACY_NAME}_\n",
            "---\n",
            f"👥 **Effectifs : {len(employees)} collaborateurs**\n",
        ]

        # Absences
        if current_leaves:
            lines.append(f"🏖️ **Absences cette semaine ({len(current_leaves)}) :**")
            emp_map = {e.id: e for e in employees}
            for lr in current_leaves:
                emp = emp_map.get(lr.employee_id)
                name = emp.full_name if emp else lr.employee_id
                lines.append(
                    f"  • {name} — {lr.leave_type.value} "
                    f"(du {lr.start_date.strftime('%d/%m')} au {lr.end_date.strftime('%d/%m')})"
                )
        else:
            lines.append("🏖️ **Aucune absence prévue cette semaine** ✅")

        # Anniversaires du mois
        month = week_start.month
        birthdays = [
            e for e in employees
            if e.birth_date and e.birth_date.month == month
            and week_start.day <= e.birth_date.day <= week_end.day
        ]
        if birthdays:
            lines.append("\n🎂 **Anniversaires :**")
            for emp in birthdays:
                lines.append(f"  • {emp.full_name} — {emp.birth_date.strftime('%d/%m')}")

        lines.extend([
            "\n---",
            "Bonne semaine à toute l'équipe ! 💊",
        ])

        return "\n".join(lines)

    def draft_custom_message(
        self,
        recipient: str,
        subject: str,
        body: str,
        formal: bool = True,
    ) -> str:
        """
        Rédige un message personnalisé.

        Args:
            recipient: Nom du destinataire.
            subject: Objet du message.
            body: Corps du message.
            formal: Style formel ou informel.

        Returns:
            Le message formaté.
        """
        greeting = f"{'Cher(e)' if formal else 'Bonjour'} {recipient},"
        closing = (
            "Je vous prie d'agréer mes salutations distinguées."
            if formal
            else "Cordialement,"
        )

        lines = [
            f"**Objet : {subject}**\n",
            f"{greeting}\n",
            body,
            f"\n{closing}",
            f"\n---",
            f"_{self.PHARMACY_NAME}_",
            f"_{self.PHARMACY_ADDRESS}_",
        ]

        return "\n".join(lines)
