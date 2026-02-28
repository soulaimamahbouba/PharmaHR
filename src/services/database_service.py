"""
PharmaHR Agent — Service Base de Données.

Gère la persistance des données avec SQLite via SQLAlchemy.
Fournit des méthodes CRUD pour toutes les entités.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import date, datetime, time
from pathlib import Path
from typing import Optional

from src.config.settings import settings, BASE_DIR
from src.models.employee import (
    Employee,
    EmployeeRole,
    ContractType,
    Diploma,
    Certification,
    LeaveBalance,
    WeeklyAvailability,
    DayAvailability,
)
from src.models.schedule import ShiftAssignment
from src.models.leave import LeaveRequest, LeaveType, LeaveStatus
from src.models.compliance import (
    ComplianceCheck,
    ComplianceCheckType,
    ComplianceStatus,
)

logger = logging.getLogger(__name__)

DATA_DIR = BASE_DIR / "data"


class DatabaseService:
    """
    Service de base de données simplifié pour le prototype.
    
    Utilise des fichiers JSON comme stockage pour permettre un fonctionnement
    immédiat sans configuration de base de données. En production, remplacer
    par SQLAlchemy + SQLite/PostgreSQL.
    """

    def __init__(self) -> None:
        self._employees: list[Employee] = []
        self._schedules: list[ShiftAssignment] = []
        self._leave_requests: list[LeaveRequest] = []
        self._compliance_checks: list[ComplianceCheck] = []
        self._initialized = False
        logger.info("DatabaseService instancié")

    def initialize(self) -> None:
        """Charge les données initiales depuis les fichiers JSON."""
        if self._initialized:
            return
        try:
            self._load_employees()
            self._load_schedules()
            self._init_sample_leave_requests()
            self._initialized = True
            logger.info(
                "Base de données initialisée — %d employés, %d créneaux, %d demandes congés",
                len(self._employees),
                len(self._schedules),
                len(self._leave_requests),
            )
        except Exception as e:
            logger.error("Erreur initialisation DB: %s", e)
            raise

    def _load_employees(self) -> None:
        """Charge les employés depuis le fichier JSON."""
        path = DATA_DIR / "sample_employees.json"
        if not path.exists():
            logger.warning("Fichier sample_employees.json introuvable")
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for emp_data in data:
            try:
                emp = Employee(**emp_data)
                self._employees.append(emp)
            except Exception as e:
                logger.warning("Erreur chargement employé %s: %s", emp_data.get("id"), e)

    def _load_schedules(self) -> None:
        """Charge les plannings depuis le fichier JSON."""
        path = DATA_DIR / "sample_schedules.json"
        if not path.exists():
            logger.warning("Fichier sample_schedules.json introuvable")
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for shift_data in data:
            try:
                shift = ShiftAssignment(
                    id=str(uuid.uuid4())[:8],
                    **shift_data,
                )
                self._schedules.append(shift)
            except Exception as e:
                logger.warning("Erreur chargement créneau: %s", e)

    def _init_sample_leave_requests(self) -> None:
        """Crée des demandes de congés exemple."""
        sample_requests = [
            LeaveRequest(
                id="LR001",
                employee_id="EMP004",
                employee_name="Lucas Petit",
                leave_type=LeaveType.CP,
                start_date=date(2026, 3, 16),
                end_date=date(2026, 3, 20),
                status=LeaveStatus.PENDING,
                reason="Vacances en famille",
                created_at=datetime(2026, 2, 25, 10, 30),
            ),
            LeaveRequest(
                id="LR002",
                employee_id="EMP009",
                employee_name="Nathalie Dubois",
                leave_type=LeaveType.FORMATION,
                start_date=date(2026, 3, 10),
                end_date=date(2026, 3, 11),
                status=LeaveStatus.APPROVED,
                reason="Formation hygiène et sécurité — renouvellement",
                approved_by="EMP001",
                decision_date=datetime(2026, 2, 26, 14, 0),
                decision_explanation="Formation obligatoire pour le poste. Effectifs suffisants les jours concernés.",
                created_at=datetime(2026, 2, 20, 9, 0),
            ),
            LeaveRequest(
                id="LR003",
                employee_id="EMP005",
                employee_name="Camille Moreau",
                leave_type=LeaveType.MALADIE,
                start_date=date(2026, 2, 24),
                end_date=date(2026, 2, 26),
                status=LeaveStatus.APPROVED,
                reason="Arrêt maladie",
                medical_certificate=True,
                approved_by="système",
                decision_date=datetime(2026, 2, 24, 8, 0),
                decision_explanation="Arrêt maladie avec certificat médical — approbation automatique.",
                created_at=datetime(2026, 2, 24, 7, 30),
            ),
            LeaveRequest(
                id="LR004",
                employee_id="EMP011",
                employee_name="Claire Fontaine",
                leave_type=LeaveType.CP,
                start_date=date(2026, 4, 6),
                end_date=date(2026, 4, 17),
                status=LeaveStatus.PENDING,
                reason="Congés d'été anticipés",
                created_at=datetime(2026, 2, 27, 16, 0),
            ),
            LeaveRequest(
                id="LR005",
                employee_id="EMP002",
                employee_name="Jean-Pierre Martin",
                leave_type=LeaveType.RTT,
                start_date=date(2026, 3, 6),
                end_date=date(2026, 3, 6),
                status=LeaveStatus.PENDING,
                reason="RTT",
                created_at=datetime(2026, 2, 28, 8, 0),
            ),
        ]
        self._leave_requests.extend(sample_requests)

    # === EMPLOYEES ===

    def get_all_employees(self) -> list[Employee]:
        """Retourne tous les employés actifs."""
        self.initialize()
        return [e for e in self._employees if e.is_active]

    def get_employee(self, employee_id: str) -> Optional[Employee]:
        """Retourne un employé par son ID."""
        self.initialize()
        for e in self._employees:
            if e.id == employee_id:
                return e
        return None

    def get_pharmacists(self) -> list[Employee]:
        """Retourne tous les pharmaciens (titulaires et adjoints)."""
        return [e for e in self.get_all_employees() if e.is_pharmacist]

    def get_employees_by_role(self, role: EmployeeRole) -> list[Employee]:
        """Retourne les employés par rôle."""
        return [e for e in self.get_all_employees() if e.role == role]

    # === SCHEDULES ===

    def get_schedules_for_date(self, target_date: date) -> list[ShiftAssignment]:
        """Retourne les créneaux d'une date donnée."""
        self.initialize()
        return [s for s in self._schedules if s.date == target_date]

    def get_schedules_for_employee(
        self, employee_id: str, start: date, end: date
    ) -> list[ShiftAssignment]:
        """Retourne les créneaux d'un employé sur une période."""
        self.initialize()
        return [
            s
            for s in self._schedules
            if s.employee_id == employee_id and start <= s.date <= end
        ]

    def get_schedules_for_range(
        self, start: date, end: date
    ) -> list[ShiftAssignment]:
        """Retourne tous les créneaux sur une période."""
        self.initialize()
        return [s for s in self._schedules if start <= s.date <= end]

    def get_all_schedules(self) -> list[ShiftAssignment]:
        """Retourne tous les créneaux."""
        self.initialize()
        return self._schedules

    def add_shift(self, shift: ShiftAssignment) -> ShiftAssignment:
        """Ajoute un créneau au planning."""
        self.initialize()
        if not shift.id:
            shift.id = str(uuid.uuid4())[:8]
        self._schedules.append(shift)
        logger.info("Créneau ajouté: %s pour %s le %s", shift.id, shift.employee_id, shift.date)
        return shift

    # === LEAVE REQUESTS ===

    def get_all_leave_requests(self) -> list[LeaveRequest]:
        """Retourne toutes les demandes de congés."""
        self.initialize()
        return self._leave_requests

    def get_pending_leave_requests(self) -> list[LeaveRequest]:
        """Retourne les demandes en attente."""
        return [lr for lr in self.get_all_leave_requests() if lr.is_pending]

    def get_leave_requests_for_employee(self, employee_id: str) -> list[LeaveRequest]:
        """Retourne les demandes d'un employé."""
        return [lr for lr in self.get_all_leave_requests() if lr.employee_id == employee_id]

    def add_leave_request(self, request: LeaveRequest) -> LeaveRequest:
        """Ajoute une nouvelle demande de congé."""
        self.initialize()
        if not request.id:
            request.id = f"LR{str(uuid.uuid4())[:6].upper()}"
        self._leave_requests.append(request)
        logger.info(
            "Demande de congé ajoutée: %s pour %s",
            request.id,
            request.employee_id,
        )
        return request

    def update_leave_request(
        self,
        request_id: str,
        status: LeaveStatus,
        approved_by: str = "",
        explanation: str = "",
    ) -> Optional[LeaveRequest]:
        """Met à jour le statut d'une demande de congé."""
        self.initialize()
        for lr in self._leave_requests:
            if lr.id == request_id:
                lr.status = status
                lr.approved_by = approved_by
                lr.decision_date = datetime.now()
                lr.decision_explanation = explanation
                logger.info("Demande %s mise à jour: %s", request_id, status.value)
                return lr
        return None

    # === COMPLIANCE ===

    def add_compliance_check(self, check: ComplianceCheck) -> ComplianceCheck:
        """Ajoute un résultat de vérification de conformité."""
        self.initialize()
        if not check.id:
            check.id = f"CC{str(uuid.uuid4())[:6].upper()}"
        self._compliance_checks.append(check)
        return check

    def get_compliance_checks(
        self, since: Optional[datetime] = None
    ) -> list[ComplianceCheck]:
        """Retourne les vérifications de conformité."""
        self.initialize()
        if since:
            return [c for c in self._compliance_checks if c.date_performed >= since]
        return self._compliance_checks

    def get_latest_compliance_by_type(
        self, check_type: ComplianceCheckType
    ) -> Optional[ComplianceCheck]:
        """Retourne la dernière vérification d'un type donné."""
        checks = [c for c in self._compliance_checks if c.check_type == check_type]
        if not checks:
            return None
        return max(checks, key=lambda c: c.date_performed)


# Singleton
db_service = DatabaseService()
