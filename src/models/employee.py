"""
PharmaHR Agent — Modèles Employé.

Définit les structures de données pour les employés, diplômes, certifications,
soldes de congés et disponibilités.
"""

from __future__ import annotations

from datetime import date, time
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EmployeeRole(str, Enum):
    """Rôles possibles en pharmacie."""

    PHARMACIEN_TITULAIRE = "pharmacien_titulaire"
    PHARMACIEN_ADJOINT = "pharmacien_adjoint"
    PREPARATEUR = "préparateur"
    ETUDIANT = "étudiant"
    RAYONNISTE = "rayonniste"


class ContractType(str, Enum):
    """Types de contrat."""

    CDI = "CDI"
    CDD = "CDD"
    INTERIM = "intérim"


class Diploma(BaseModel):
    """Diplôme d'un employé."""

    name: str = Field(..., description="Nom du diplôme")
    institution: str = Field(..., description="Établissement délivrant le diplôme")
    date_obtained: date = Field(..., description="Date d'obtention")
    expiry_date: Optional[date] = Field(
        None, description="Date d'expiration (si applicable)"
    )
    is_valid: bool = Field(default=True, description="Diplôme toujours valide")


class Certification(BaseModel):
    """Certification professionnelle."""

    name: str = Field(..., description="Nom de la certification")
    issuing_body: str = Field(..., description="Organisme certificateur")
    date_obtained: date = Field(..., description="Date d'obtention")
    expiry_date: Optional[date] = Field(None, description="Date d'expiration")
    is_mandatory: bool = Field(
        default=False, description="Certification obligatoire pour le poste"
    )
    dpc_compliant: bool = Field(
        default=False,
        description="Conforme au DPC (Développement Professionnel Continu)",
    )

    @property
    def is_expired(self) -> bool:
        """Vérifie si la certification est expirée."""
        if self.expiry_date is None:
            return False
        return date.today() > self.expiry_date

    @property
    def days_until_expiry(self) -> Optional[int]:
        """Nombre de jours avant expiration."""
        if self.expiry_date is None:
            return None
        return (self.expiry_date - date.today()).days


class LeaveBalance(BaseModel):
    """Soldes de congés d'un employé."""

    conges_payes: float = Field(default=25.0, description="Congés payés restants (jours)")
    rtt: float = Field(default=10.0, description="RTT restants (jours)")
    conges_maladie_pris: int = Field(
        default=0, description="Jours maladie pris cette année"
    )
    conges_formation: float = Field(
        default=5.0, description="Jours de formation restants"
    )
    conges_exceptionnels: float = Field(
        default=0.0, description="Congés exceptionnels restants"
    )


class DayAvailability(BaseModel):
    """Disponibilité pour un jour donné."""

    available: bool = Field(default=True, description="Disponible ce jour")
    start_time: Optional[time] = Field(None, description="Heure de début disponibilité")
    end_time: Optional[time] = Field(None, description="Heure de fin disponibilité")
    preference: str = Field(
        default="flexible",
        description="Préférence: matin, après-midi, journée, flexible",
    )


class WeeklyAvailability(BaseModel):
    """Disponibilités hebdomadaires d'un employé."""

    lundi: DayAvailability = Field(default_factory=DayAvailability)
    mardi: DayAvailability = Field(default_factory=DayAvailability)
    mercredi: DayAvailability = Field(default_factory=DayAvailability)
    jeudi: DayAvailability = Field(default_factory=DayAvailability)
    vendredi: DayAvailability = Field(default_factory=DayAvailability)
    samedi: DayAvailability = Field(default_factory=DayAvailability)
    dimanche: DayAvailability = Field(
        default_factory=lambda: DayAvailability(available=False)
    )


class Employee(BaseModel):
    """Modèle complet d'un employé de pharmacie."""

    id: str = Field(..., description="Identifiant unique")
    first_name: str = Field(..., description="Prénom")
    last_name: str = Field(..., description="Nom de famille")
    email: str = Field(default="", description="Adresse email")
    phone: str = Field(default="", description="Numéro de téléphone")
    role: EmployeeRole = Field(..., description="Rôle en pharmacie")
    contract_type: ContractType = Field(..., description="Type de contrat")
    weekly_hours: float = Field(..., description="Heures contractuelles par semaine")
    hire_date: date = Field(..., description="Date d'embauche")
    is_active: bool = Field(default=True, description="Employé actif")
    diplomas: list[Diploma] = Field(default_factory=list, description="Diplômes")
    certifications: list[Certification] = Field(
        default_factory=list, description="Certifications"
    )
    leave_balance: LeaveBalance = Field(
        default_factory=LeaveBalance, description="Soldes de congés"
    )
    availability: WeeklyAvailability = Field(
        default_factory=WeeklyAvailability, description="Disponibilités"
    )

    @property
    def full_name(self) -> str:
        """Nom complet de l'employé."""
        return f"{self.first_name} {self.last_name}"

    @property
    def is_pharmacist(self) -> bool:
        """Vérifie si l'employé est pharmacien (titulaire ou adjoint)."""
        return self.role in (
            EmployeeRole.PHARMACIEN_TITULAIRE,
            EmployeeRole.PHARMACIEN_ADJOINT,
        )

    @property
    def can_handle_controlled_substances(self) -> bool:
        """Vérifie si l'employé peut manipuler des substances contrôlées."""
        return self.role in (
            EmployeeRole.PHARMACIEN_TITULAIRE,
            EmployeeRole.PHARMACIEN_ADJOINT,
            EmployeeRole.PREPARATEUR,
        )

    @property
    def expiring_certifications(self) -> list[Certification]:
        """Retourne les certifications expirant dans les 90 prochains jours."""
        result = []
        for cert in self.certifications:
            days = cert.days_until_expiry
            if days is not None and 0 < days <= 90:
                result.append(cert)
        return result

    @property
    def expired_certifications(self) -> list[Certification]:
        """Retourne les certifications déjà expirées."""
        return [c for c in self.certifications if c.is_expired]
