"""
PharmaHR Agent — Module Gestion des Congés (Leave Management).

Traite les demandes de congés, vérifie les soldes et l'impact
sur les effectifs, avec décision explicable.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Optional

from src.models.leave import LeaveRequest, LeaveType, LeaveStatus
from src.models.employee import Employee
from src.agent.decision_engine import decision_engine
from src.services.database_service import db_service
from src.config.settings import settings

logger = logging.getLogger(__name__)


class LeaveManagementModule:
    """
    Agent de gestion des congés et absences.

    Responsabilités :
    - Évaluer les demandes de congés
    - Vérifier les soldes
    - Analyser l'impact sur les plannings
    - Décider (approuver/refuser) avec justification
    """

    def __init__(self) -> None:
        logger.info("LeaveManagementModule initialisé")

    def process_leave_request(self, request: LeaveRequest) -> dict:
        """
        Traite une demande de congé complète.

        Args:
            request: La demande de congé à traiter.

        Returns:
            Dict avec la décision, le score et l'explication.
        """
        employee = db_service.get_employee(request.employee_id)
        if not employee:
            return {
                "status": "error",
                "message": f"Employé {request.employee_id} introuvable.",
            }

        # Vérifier le solde
        balance_check = self._check_leave_balance(employee, request)

        # Calculer l'impact sur les effectifs
        impact = self._analyze_staffing_impact(request)

        # Utiliser le moteur de décision
        decision = decision_engine.evaluate_leave_request(
            employee_id=request.employee_id,
            leave_days=request.duration_days,
            leave_balance=balance_check["available"],
            pharmacists_available=impact["pharmacists_available"],
            min_pharmacists=settings.min_pharmacists_on_site,
            is_pharmacist=employee.is_pharmacist,
            concurrent_leaves=impact["concurrent_leaves"],
            total_employees=len(db_service.get_all_employees()),
            has_medical_cert=request.medical_certificate,
            is_mandatory_training=(
                request.leave_type == LeaveType.FORMATION
                and "obligatoire" in request.reason.lower()
            ),
        )

        # Appliquer la décision
        new_status = (
            LeaveStatus.APPROVED if decision.selected_option == "approve"
            else LeaveStatus.REJECTED
        )

        # Mettre à jour la demande
        updated = db_service.update_leave_request(
            request_id=request.id,
            status=new_status,
            approved_by="PharmaHR Agent",
            explanation=decision.explanation_fr,
        )

        logger.info(
            "Demande %s traitée: %s (score=%.1f)",
            request.id,
            new_status.value,
            decision.options[0].total_score if decision.options else 0,
        )

        return {
            "status": new_status.value,
            "score": decision.options[0].total_score if decision.options else 0,
            "explanation": decision.explanation_fr,
            "balance_check": balance_check,
            "impact": impact,
        }

    def _check_leave_balance(
        self, employee: Employee, request: LeaveRequest
    ) -> dict:
        """Vérifie le solde de congés disponible."""
        balance = employee.leave_balance
        type_mapping = {
            LeaveType.CP: ("conges_payes", balance.conges_payes),
            LeaveType.RTT: ("rtt", balance.rtt),
            LeaveType.FORMATION: ("conges_formation", balance.conges_formation),
            LeaveType.EXCEPTIONNEL: ("conges_exceptionnels", balance.conges_exceptionnels),
        }

        if request.leave_type in type_mapping:
            field_name, available = type_mapping[request.leave_type]
            sufficient = available >= request.duration_days
            return {
                "type": request.leave_type.label_fr,
                "requested": request.duration_days,
                "available": available,
                "sufficient": sufficient,
                "remaining_after": max(0, available - request.duration_days),
                "message": (
                    f"Solde suffisant : {available} jours disponibles pour {request.duration_days} demandés."
                    if sufficient
                    else f"Solde insuffisant : {available} jours disponibles pour {request.duration_days} demandés."
                ),
            }

        # Maladie, maternité — pas de solde à vérifier
        return {
            "type": request.leave_type.label_fr,
            "requested": request.duration_days,
            "available": float("inf"),
            "sufficient": True,
            "remaining_after": None,
            "message": f"{request.leave_type.label_fr} — Pas de limitation de solde.",
        }

    def _analyze_staffing_impact(self, request: LeaveRequest) -> dict:
        """Analyse l'impact de l'absence sur les effectifs."""
        # Compter les congés simultanés
        all_requests = db_service.get_all_leave_requests()
        concurrent = [
            lr for lr in all_requests
            if lr.id != request.id
            and lr.status in (LeaveStatus.APPROVED, LeaveStatus.PENDING)
            and lr.start_date <= request.end_date
            and lr.end_date >= request.start_date
        ]

        # Vérifier couverture pharmacien
        pharmacists = db_service.get_pharmacists()
        absent_pharmacists = [
            lr for lr in concurrent
            if any(p.id == lr.employee_id for p in pharmacists)
        ]

        employee = db_service.get_employee(request.employee_id)
        requesting_is_pharmacist = employee.is_pharmacist if employee else False
        total_pharmacists = len(pharmacists)
        absent_count = len(absent_pharmacists) + (1 if requesting_is_pharmacist else 0)

        return {
            "concurrent_leaves": len(concurrent),
            "concurrent_details": [lr.summary_fr for lr in concurrent[:5]],
            "pharmacists_total": total_pharmacists,
            "pharmacists_absent": absent_count,
            "pharmacists_available": total_pharmacists - absent_count,
            "staffing_risk": (
                "critical" if total_pharmacists - absent_count < settings.min_pharmacists_on_site
                else "moderate" if len(concurrent) >= 3
                else "low"
            ),
        }

    def get_leave_summary(self) -> dict:
        """Retourne un résumé de la situation des congés."""
        all_requests = db_service.get_all_leave_requests()
        pending = [lr for lr in all_requests if lr.status == LeaveStatus.PENDING]
        approved = [lr for lr in all_requests if lr.status == LeaveStatus.APPROVED]
        rejected = [lr for lr in all_requests if lr.status == LeaveStatus.REJECTED]

        return {
            "total": len(all_requests),
            "pending": len(pending),
            "approved": len(approved),
            "rejected": len(rejected),
            "pending_details": [lr.summary_fr for lr in pending],
            "upcoming_approved": [
                lr.summary_fr for lr in approved
                if lr.start_date >= date.today()
            ],
        }

    def get_team_balances(self) -> list[dict]:
        """Retourne les soldes de congés de toute l'équipe."""
        employees = db_service.get_all_employees()
        balances = []
        for emp in employees:
            b = emp.leave_balance
            balances.append({
                "employee_id": emp.id,
                "name": emp.full_name,
                "role": emp.role.value,
                "conges_payes": b.conges_payes,
                "rtt": b.rtt,
                "formation": b.conges_formation,
                "maladie_pris": b.conges_maladie_pris,
            })
        return balances
