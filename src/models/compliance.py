"""
PharmaHR Agent — Modèles Conformité / Compliance.

Structures de données pour les vérifications de conformité réglementaire.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ComplianceStatus(str, Enum):
    """Statut d'une vérification de conformité."""

    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"

    @property
    def label_fr(self) -> str:
        labels = {
            "pass": "Conforme",
            "fail": "Non conforme",
            "warning": "Attention requise",
        }
        return labels.get(self.value, self.value)

    @property
    def color(self) -> str:
        colors = {"pass": "green", "fail": "red", "warning": "orange"}
        return colors.get(self.value, "gray")

    @property
    def icon(self) -> str:
        icons = {"pass": "✅", "fail": "❌", "warning": "⚠️"}
        return icons.get(self.value, "❓")


class ComplianceCheckType(str, Enum):
    """Types de vérifications de conformité."""

    PHARMACIST_PRESENCE = "pharmacist_presence"
    WORK_HOURS_LIMIT = "work_hours_limit"
    REST_PERIOD = "rest_period"
    DIPLOMA_VALIDITY = "diploma_validity"
    CERTIFICATION_DPC = "certification_dpc"
    CONTROLLED_SUBSTANCES = "controlled_substances"
    SCHEDULE_LEGALITY = "schedule_legality"
    LEAVE_COMPLIANCE = "leave_compliance"
    TRAINING_MANDATORY = "training_mandatory"

    @property
    def label_fr(self) -> str:
        labels = {
            "pharmacist_presence": "Présence pharmacien",
            "work_hours_limit": "Limite heures de travail",
            "rest_period": "Repos entre postes",
            "diploma_validity": "Validité des diplômes",
            "certification_dpc": "Certifications DPC",
            "controlled_substances": "Substances contrôlées",
            "schedule_legality": "Légalité du planning",
            "leave_compliance": "Conformité des congés",
            "training_mandatory": "Formations obligatoires",
        }
        return labels.get(self.value, self.value)

    @property
    def regulation_reference(self) -> str:
        """Référence réglementaire associée."""
        refs = {
            "pharmacist_presence": "Art. L5125-20 CSP — Présence obligatoire d'un pharmacien",
            "work_hours_limit": "Art. L3121-18 Code du travail — Durée maximale hebdomadaire",
            "rest_period": "Art. L3131-1 Code du travail — Repos quotidien minimum 11h",
            "diploma_validity": "Art. L4221-1 CSP — Conditions d'exercice de la pharmacie",
            "certification_dpc": "Art. R4021-1 CSP — Développement Professionnel Continu",
            "controlled_substances": "Art. R5132-1 CSP — Substances vénéneuses",
            "schedule_legality": "Art. L3171-1 Code du travail — Affichage des horaires",
            "leave_compliance": "Art. L3141-1 Code du travail — Congés payés",
            "training_mandatory": "Arrêté du 28 novembre 2016 — Formation continue officinale",
        }
        return refs.get(self.value, "Référence non spécifiée")


class ComplianceCheck(BaseModel):
    """Résultat d'une vérification de conformité."""

    id: Optional[str] = Field(None, description="Identifiant unique")
    check_type: ComplianceCheckType = Field(
        ..., description="Type de vérification"
    )
    date_performed: datetime = Field(
        default_factory=datetime.now, description="Date de vérification"
    )
    status: ComplianceStatus = Field(..., description="Résultat de la vérification")
    details: str = Field(..., description="Détails de la vérification")
    affected_employees: list[str] = Field(
        default_factory=list, description="Employés concernés"
    )
    regulation_reference: str = Field(
        default="", description="Référence réglementaire"
    )
    remediation_actions: list[str] = Field(
        default_factory=list, description="Actions correctives recommandées"
    )
    is_blocking: bool = Field(
        default=False,
        description="Est-ce que cette non-conformité bloque la validation ?",
    )
    due_date: Optional[date] = Field(
        None, description="Date limite pour la mise en conformité"
    )

    @property
    def summary_fr(self) -> str:
        """Résumé en français de la vérification."""
        return (
            f"{self.status.icon} {self.check_type.label_fr}: {self.status.label_fr} "
            f"— {self.details}"
        )


class ComplianceReport(BaseModel):
    """Rapport global de conformité."""

    report_date: datetime = Field(
        default_factory=datetime.now, description="Date du rapport"
    )
    checks: list[ComplianceCheck] = Field(
        default_factory=list, description="Toutes les vérifications"
    )
    overall_score: float = Field(
        default=0.0, description="Score global de conformité (0-100)"
    )
    summary: str = Field(default="", description="Résumé du rapport")
    critical_issues: int = Field(
        default=0, description="Nombre de problèmes critiques"
    )
    warnings: int = Field(default=0, description="Nombre d'avertissements")

    @property
    def passed_checks(self) -> list[ComplianceCheck]:
        """Vérifications réussies."""
        return [c for c in self.checks if c.status == ComplianceStatus.PASS]

    @property
    def failed_checks(self) -> list[ComplianceCheck]:
        """Vérifications échouées."""
        return [c for c in self.checks if c.status == ComplianceStatus.FAIL]

    @property
    def warning_checks(self) -> list[ComplianceCheck]:
        """Vérifications avec avertissement."""
        return [c for c in self.checks if c.status == ComplianceStatus.WARNING]

    def compute_score(self) -> float:
        """Calcule le score global de conformité."""
        if not self.checks:
            return 100.0
        total = len(self.checks)
        passed = len(self.passed_checks)
        warnings = len(self.warning_checks)
        score = ((passed + warnings * 0.5) / total) * 100
        self.overall_score = round(score, 1)
        self.critical_issues = len(self.failed_checks)
        self.warnings = len(self.warning_checks)
        return self.overall_score
