"""
PharmaHR Agent — Modèles Planning / Schedule.

Structures de données pour la gestion des plannings et affectations.
"""

import datetime as _dt
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from src.models.employee import EmployeeRole


class ShiftAssignment(BaseModel):
    """Affectation d'un créneau horaire à un employé."""

    id: Optional[str] = Field(None, description="Identifiant unique")
    employee_id: str = Field(..., description="Identifiant de l'employé")
    employee_name: str = Field(default="", description="Nom complet (cache)")
    date: _dt.date = Field(..., description="Date du créneau")
    start_time: _dt.time = Field(..., description="Heure de début")
    end_time: _dt.time = Field(..., description="Heure de fin")
    role_during_shift: EmployeeRole = Field(
        ..., description="Rôle exercé pendant le créneau"
    )
    location: str = Field(
        default="officine", description="Lieu (officine, back-office, livraison)"
    )
    is_on_call: bool = Field(default=False, description="Créneau de garde")
    notes: str = Field(default="", description="Notes additionnelles")
    created_at: _dt.datetime = Field(
        default_factory=_dt.datetime.now, description="Date de création"
    )

    @property
    def duration_hours(self) -> float:
        """Durée du créneau en heures."""
        start_dt = _dt.datetime.combine(self.date, self.start_time)
        end_dt = _dt.datetime.combine(self.date, self.end_time)
        if end_dt < start_dt:
            end_dt += _dt.timedelta(days=1)
        return (end_dt - start_dt).total_seconds() / 3600

    @field_validator("end_time")
    @classmethod
    def validate_shift_duration(cls, v: _dt.time, info) -> _dt.time:
        """Valide que le créneau n'est pas vide."""
        if "start_time" in info.data and v == info.data["start_time"]:
            raise ValueError("Le créneau ne peut pas avoir une durée nulle.")
        return v


class DailySchedule(BaseModel):
    """Planning d'une journée."""

    date: _dt.date = Field(..., description="Date du planning")
    shifts: list[ShiftAssignment] = Field(
        default_factory=list, description="Créneaux de la journée"
    )

    @property
    def total_staff_hours(self) -> float:
        """Total d'heures de personnel pour la journée."""
        return sum(s.duration_hours for s in self.shifts)

    @property
    def pharmacist_count(self) -> int:
        """Nombre de pharmaciens planifiés."""
        return len(
            [
                s
                for s in self.shifts
                if s.role_during_shift
                in (EmployeeRole.PHARMACIEN_TITULAIRE, EmployeeRole.PHARMACIEN_ADJOINT)
            ]
        )

    @property
    def has_minimum_pharmacist(self) -> bool:
        """Vérifie qu'au moins un pharmacien est présent."""
        return self.pharmacist_count >= 1


class WeeklySchedule(BaseModel):
    """Planning d'une semaine."""

    week_number: int = Field(..., description="Numéro de semaine ISO")
    year: int = Field(..., description="Année")
    days: list[DailySchedule] = Field(
        default_factory=list, description="Jours de la semaine"
    )
    is_published: bool = Field(default=False, description="Planning publié")
    published_at: Optional[_dt.datetime] = Field(None, description="Date de publication")
    generated_by: str = Field(
        default="agent", description="Généré par (agent ou manuel)"
    )
    decision_explanation: str = Field(
        default="", description="Explication de la décision de planification"
    )
    compliance_score: float = Field(
        default=0.0, description="Score de conformité (0-100)"
    )

    @property
    def total_hours(self) -> float:
        """Total d'heures planifiées pour la semaine."""
        return sum(d.total_staff_hours for d in self.days)

    @property
    def all_shifts(self) -> list[ShiftAssignment]:
        """Tous les créneaux de la semaine."""
        shifts = []
        for day in self.days:
            shifts.extend(day.shifts)
        return shifts


class ScheduleConflict(BaseModel):
    """Conflit détecté dans le planning."""

    conflict_type: str = Field(
        ...,
        description="Type: double_booking, overtime, insufficient_rest, no_pharmacist",
    )
    severity: str = Field(..., description="Sévérité: critical, warning, info")
    affected_employees: list[str] = Field(
        default_factory=list, description="Employés concernés"
    )
    date: _dt.date = Field(..., description="Date du conflit")
    description: str = Field(..., description="Description du conflit")
    suggested_resolution: str = Field(
        default="", description="Résolution suggérée"
    )
