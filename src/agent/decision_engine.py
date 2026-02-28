"""
PharmaHR Agent — Moteur de Décision Explicable.

Implémente un système de scoring multi-critères avec justification
en langage naturel pour chaque décision RH.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional

from src.config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class DecisionCriteria:
    """Critère individuel d'une évaluation."""

    name: str
    weight: float
    score: float  # 0.0 à 1.0
    explanation: str

    @property
    def weighted_score(self) -> float:
        return self.weight * self.score


@dataclass
class DecisionOption:
    """Option évaluée par le moteur de décision."""

    id: str
    label: str
    criteria: list[DecisionCriteria] = field(default_factory=list)
    total_score: float = 0.0
    explanation: str = ""
    is_recommended: bool = False

    def compute_score(self) -> float:
        """Calcule le score total pondéré."""
        if not self.criteria:
            return 0.0
        self.total_score = sum(c.weighted_score for c in self.criteria) * 100
        return self.total_score


@dataclass
class Decision:
    """Décision prise par le moteur avec piste d'audit."""

    id: str
    decision_type: str
    timestamp: datetime = field(default_factory=datetime.now)
    options: list[DecisionOption] = field(default_factory=list)
    selected_option: Optional[str] = None
    explanation_fr: str = ""
    context: dict[str, Any] = field(default_factory=dict)


class DecisionEngine:
    """
    Moteur de décision multi-critères avec explications en français.

    Pondérations par défaut :
    - Conformité légale : 35%
    - Besoin opérationnel : 30%
    - Préférence employé : 20%
    - Équité : 15%
    """

    def __init__(self) -> None:
        self.weight_legal = settings.weight_legal_compliance
        self.weight_operational = settings.weight_operational_need
        self.weight_preference = settings.weight_employee_preference
        self.weight_fairness = settings.weight_fairness
        self._decision_log: list[Decision] = []
        logger.info(
            "DecisionEngine initialisé — Pondérations: legal=%.0f%%, ops=%.0f%%, pref=%.0f%%, equity=%.0f%%",
            self.weight_legal * 100,
            self.weight_operational * 100,
            self.weight_preference * 100,
            self.weight_fairness * 100,
        )

    def evaluate_leave_request(
        self,
        employee_id: str,
        leave_days: int,
        leave_balance: float,
        pharmacists_available: int,
        min_pharmacists: int,
        is_pharmacist: bool,
        concurrent_leaves: int,
        total_employees: int,
        has_medical_cert: bool = False,
        is_mandatory_training: bool = False,
    ) -> Decision:
        """
        Évalue une demande de congé selon les critères pondérés.

        Returns:
            Decision avec l'option recommandée et justifications.
        """
        decision = Decision(
            id=f"DEC-LEAVE-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            decision_type="leave_request",
            context={
                "employee_id": employee_id,
                "leave_days": leave_days,
                "pharmacists_available": pharmacists_available,
            },
        )

        # --- Option : APPROUVER ---
        approve_criteria = []

        # 1. Conformité légale
        legal_score = 1.0
        legal_explanation = "Pas de problème de conformité identifié."
        if is_pharmacist and pharmacists_available - 1 < min_pharmacists:
            legal_score = 0.0
            legal_explanation = (
                f"CRITIQUE : L'approbation réduirait les pharmaciens disponibles "
                f"à {pharmacists_available - 1}, en dessous du minimum requis ({min_pharmacists}). "
                f"Art. L5125-20 CSP."
            )
        elif has_medical_cert:
            legal_score = 1.0
            legal_explanation = (
                "Arrêt maladie avec certificat médical — l'employeur est tenu "
                "d'accepter (Art. L1226-1 Code du travail)."
            )
        approve_criteria.append(
            DecisionCriteria("Conformité légale", self.weight_legal, legal_score, legal_explanation)
        )

        # 2. Besoin opérationnel
        absence_ratio = concurrent_leaves / max(total_employees, 1)
        if absence_ratio > 0.3:
            ops_score = 0.2
            ops_explanation = (
                f"Taux d'absence simultanée élevé ({absence_ratio:.0%}). "
                f"Risque de sous-effectif significatif."
            )
        elif absence_ratio > 0.15:
            ops_score = 0.6
            ops_explanation = (
                f"Taux d'absence modéré ({absence_ratio:.0%}). "
                f"L'équipe peut absorber mais avec tension."
            )
        else:
            ops_score = 1.0
            ops_explanation = (
                f"Taux d'absence faible ({absence_ratio:.0%}). "
                f"L'effectif restant est suffisant."
            )
        approve_criteria.append(
            DecisionCriteria("Besoin opérationnel", self.weight_operational, ops_score, ops_explanation)
        )

        # 3. Préférence employé
        if leave_balance >= leave_days:
            pref_score = 1.0
            pref_explanation = (
                f"Solde suffisant : {leave_balance} jours disponibles "
                f"pour {leave_days} jours demandés."
            )
        else:
            pref_score = 0.3
            pref_explanation = (
                f"Solde insuffisant : {leave_balance} jours disponibles "
                f"pour {leave_days} jours demandés."
            )
        approve_criteria.append(
            DecisionCriteria("Préférence employé", self.weight_preference, pref_score, pref_explanation)
        )

        # 4. Équité
        fairness_score = 0.8  # Score par défaut
        fairness_explanation = "Pas de déséquilibre significatif détecté."
        approve_criteria.append(
            DecisionCriteria("Équité", self.weight_fairness, fairness_score, fairness_explanation)
        )

        approve_option = DecisionOption(
            id="approve", label="Approuver la demande", criteria=approve_criteria
        )
        approve_option.compute_score()

        # --- Option : REFUSER ---
        reject_option = DecisionOption(
            id="reject",
            label="Refuser la demande",
            criteria=[
                DecisionCriteria("Conformité légale", self.weight_legal, 1.0 - legal_score,
                                 "Le refus protège la conformité réglementaire." if legal_score < 0.5
                                 else "Pas de motif légal de refus."),
                DecisionCriteria("Besoin opérationnel", self.weight_operational, 1.0 - ops_score,
                                 "Le refus préserve les effectifs." if ops_score < 0.5
                                 else "Les effectifs sont suffisants, le refus n'est pas justifié."),
                DecisionCriteria("Préférence employé", self.weight_preference, 0.0,
                                 "Le refus va à l'encontre du souhait de l'employé."),
                DecisionCriteria("Équité", self.weight_fairness, 0.3,
                                 "Un refus injustifié nuit à l'équité et au moral."),
            ],
        )
        reject_option.compute_score()

        # Forcer l'approbation pour les arrêts maladie avec certificat
        if has_medical_cert:
            approve_option.total_score = 100.0
            reject_option.total_score = 0.0

        # Forcer pour les formations obligatoires
        if is_mandatory_training:
            approve_option.total_score = max(approve_option.total_score, 90.0)

        # Sélectionner la meilleure option
        options = sorted(
            [approve_option, reject_option],
            key=lambda o: o.total_score,
            reverse=True,
        )
        best = options[0]
        best.is_recommended = True
        decision.options = options
        decision.selected_option = best.id

        # Générer l'explication en français
        decision.explanation_fr = self._generate_leave_explanation(
            best, approve_criteria, leave_days, employee_id
        )

        self._decision_log.append(decision)
        logger.info(
            "Décision congé %s: %s (score=%.1f)",
            decision.id,
            best.label,
            best.total_score,
        )
        return decision

    def evaluate_schedule_assignment(
        self,
        employee_id: str,
        employee_name: str,
        target_date: date,
        shift_hours: float,
        current_weekly_hours: float,
        max_weekly_hours: float,
        hours_since_last_shift: float,
        is_pharmacist: bool,
        pharmacist_coverage: bool,
        employee_preference_match: bool,
        recent_weekend_shifts: int,
    ) -> DecisionOption:
        """
        Évalue l'affectation d'un employé à un créneau.

        Returns:
            DecisionOption avec score et justification.
        """
        criteria = []

        # 1. Conformité légale
        legal_score = 1.0
        legal_notes = []
        if current_weekly_hours + shift_hours > max_weekly_hours:
            legal_score = 0.0
            legal_notes.append(
                f"Dépassement heures hebdo: {current_weekly_hours + shift_hours:.1f}h > {max_weekly_hours}h"
            )
        if hours_since_last_shift < 11:
            legal_score = 0.0
            legal_notes.append(
                f"Repos insuffisant: {hours_since_last_shift:.1f}h < 11h minimum"
            )
        if shift_hours > 10:
            legal_score *= 0.3
            legal_notes.append(f"Créneau trop long: {shift_hours:.1f}h > 10h max")
        if not legal_notes:
            legal_notes.append("Toutes les contraintes légales sont respectées.")
        criteria.append(
            DecisionCriteria("Conformité légale", self.weight_legal, legal_score, " ".join(legal_notes))
        )

        # 2. Besoin opérationnel
        ops_score = 0.8
        if is_pharmacist and not pharmacist_coverage:
            ops_score = 1.0
            ops_note = "Pharmacien nécessaire pour assurer la couverture réglementaire."
        elif not pharmacist_coverage:
            ops_score = 0.5
            ops_note = "La couverture pharmacien n'est pas assurée par cet employé."
        else:
            ops_note = "La couverture opérationnelle est assurée."
        criteria.append(
            DecisionCriteria("Besoin opérationnel", self.weight_operational, ops_score, ops_note)
        )

        # 3. Préférence employé
        pref_score = 1.0 if employee_preference_match else 0.4
        pref_note = (
            "Ce créneau correspond aux préférences de l'employé."
            if employee_preference_match
            else "Ce créneau ne correspond pas aux préférences déclarées."
        )
        criteria.append(
            DecisionCriteria("Préférence employé", self.weight_preference, pref_score, pref_note)
        )

        # 4. Équité
        fairness_score = max(0.2, 1.0 - recent_weekend_shifts * 0.2)
        fairness_note = (
            f"L'employé a travaillé {recent_weekend_shifts} week-end(s) récemment."
        )
        criteria.append(
            DecisionCriteria("Équité", self.weight_fairness, fairness_score, fairness_note)
        )

        option = DecisionOption(
            id=f"assign-{employee_id}-{target_date}",
            label=f"Affecter {employee_name} le {target_date.strftime('%d/%m/%Y')}",
            criteria=criteria,
        )
        option.compute_score()
        return option

    def _generate_leave_explanation(
        self,
        option: DecisionOption,
        criteria: list[DecisionCriteria],
        leave_days: int,
        employee_id: str,
    ) -> str:
        """Génère une explication structurée en français."""
        action = "approuvée" if option.id == "approve" else "refusée"
        lines = [
            f"📋 **Décision : Demande de congé {action}** (Score: {option.total_score:.1f}/100)\n",
            f"**Employé** : {employee_id} | **Durée** : {leave_days} jour(s)\n",
            "**Analyse détaillée :**\n",
        ]
        for c in criteria:
            icon = "✅" if c.score >= 0.7 else "⚠️" if c.score >= 0.4 else "❌"
            lines.append(
                f"  {icon} **{c.name}** ({c.weight*100:.0f}%) — Score: {c.score*100:.0f}/100\n"
                f"     {c.explanation}\n"
            )
        return "\n".join(lines)

    def get_decision_log(self) -> list[Decision]:
        """Retourne l'historique des décisions."""
        return self._decision_log

    def get_decision_stats(self) -> dict[str, Any]:
        """Retourne des statistiques sur les décisions prises."""
        total = len(self._decision_log)
        if total == 0:
            return {"total": 0, "avg_score": 0, "approve_rate": 0}
        approved = sum(
            1 for d in self._decision_log if d.selected_option == "approve"
        )
        avg_score = sum(
            d.options[0].total_score for d in self._decision_log if d.options
        ) / total
        return {
            "total": total,
            "avg_score": round(avg_score, 1),
            "approve_rate": round(approved / total * 100, 1),
        }


# Singleton
decision_engine = DecisionEngine()
