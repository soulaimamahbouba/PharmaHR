"""
PharmaHR Agent — Modèles Congés / Leave.

Structures de données pour la gestion des demandes de congés et absences.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class LeaveType(str, Enum):
    """Types de congés."""

    CP = "CP"  # Congés payés
    RTT = "RTT"  # Réduction du temps de travail
    MALADIE = "maladie"  # Arrêt maladie
    MATERNITE = "maternité"  # Congé maternité
    PATERNITE = "paternité"  # Congé paternité
    FORMATION = "formation"  # Congé de formation (DPC)
    EXCEPTIONNEL = "exceptionnel"  # Congé exceptionnel (mariage, décès, etc.)
    SANS_SOLDE = "sans_solde"  # Congé sans solde

    @property
    def label_fr(self) -> str:
        """Libellé en français."""
        labels = {
            "CP": "Congés payés",
            "RTT": "RTT",
            "maladie": "Arrêt maladie",
            "maternité": "Congé maternité",
            "paternité": "Congé paternité",
            "formation": "Congé de formation",
            "exceptionnel": "Congé exceptionnel",
            "sans_solde": "Congé sans solde",
        }
        return labels.get(self.value, self.value)


class LeaveStatus(str, Enum):
    """Statuts d'une demande de congé."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"

    @property
    def label_fr(self) -> str:
        """Libellé en français."""
        labels = {
            "pending": "En attente",
            "approved": "Approuvé",
            "rejected": "Refusé",
            "cancelled": "Annulé",
        }
        return labels.get(self.value, self.value)

    @property
    def color(self) -> str:
        """Couleur associée pour l'UI."""
        colors = {
            "pending": "orange",
            "approved": "green",
            "rejected": "red",
            "cancelled": "gray",
        }
        return colors.get(self.value, "gray")


class LeaveRequest(BaseModel):
    """Demande de congé."""

    id: Optional[str] = Field(None, description="Identifiant unique")
    employee_id: str = Field(..., description="Identifiant de l'employé")
    employee_name: str = Field(default="", description="Nom complet (cache)")
    leave_type: LeaveType = Field(..., description="Type de congé")
    start_date: date = Field(..., description="Date de début")
    end_date: date = Field(..., description="Date de fin")
    status: LeaveStatus = Field(
        default=LeaveStatus.PENDING, description="Statut de la demande"
    )
    reason: str = Field(default="", description="Motif de la demande")
    medical_certificate: bool = Field(
        default=False, description="Certificat médical fourni"
    )
    approved_by: Optional[str] = Field(None, description="Approuvé par")
    decision_date: Optional[datetime] = Field(None, description="Date de la décision")
    decision_explanation: str = Field(
        default="", description="Explication de la décision"
    )
    created_at: datetime = Field(
        default_factory=datetime.now, description="Date de création"
    )
    impact_analysis: str = Field(
        default="",
        description="Analyse d'impact sur le planning",
    )

    @property
    def duration_days(self) -> int:
        """Nombre de jours de congé demandés (jours ouvrés approximatifs)."""
        total = 0
        current = self.start_date
        from datetime import timedelta
        while current <= self.end_date:
            if current.weekday() < 5:  # Lundi à Vendredi
                total += 1
            current += timedelta(days=1)
        return total

    @property
    def is_pending(self) -> bool:
        """Vérifie si la demande est en attente."""
        return self.status == LeaveStatus.PENDING

    @property
    def requires_medical_certificate(self) -> bool:
        """Vérifie si un certificat médical est requis."""
        return self.leave_type in (LeaveType.MALADIE, LeaveType.MATERNITE, LeaveType.PATERNITE)

    @property
    def summary_fr(self) -> str:
        """Résumé en français de la demande."""
        return (
            f"{self.employee_name} — {self.leave_type.label_fr} "
            f"du {self.start_date.strftime('%d/%m/%Y')} "
            f"au {self.end_date.strftime('%d/%m/%Y')} "
            f"({self.duration_days} jours) — {self.status.label_fr}"
        )
