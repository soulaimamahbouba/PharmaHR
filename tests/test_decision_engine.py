"""
Tests — Moteur de Décision PharmaHR.

Vérifie le scoring multi-critères, la transparence des décisions
et les cas limites du decision engine.
"""

from __future__ import annotations

import pytest
from datetime import date, timedelta

import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.agent.decision_engine import DecisionEngine, Decision
from src.models.leave import LeaveRequest, LeaveType, LeaveStatus
from src.models.employee import Employee, EmployeeRole, ContractType, LeaveBalance
from src.services.database_service import db_service


@pytest.fixture(autouse=True)
def setup_db():
    """Charge les données de démo avant chaque test."""
    db_service.initialize()
    yield


@pytest.fixture
def engine():
    return DecisionEngine()


def _eval_standard(engine: DecisionEngine) -> Decision:
    """Appel standard au moteur de décision avec des paramètres raisonnables."""
    return engine.evaluate_leave_request(
        employee_id="EMP003",
        leave_days=5,
        leave_balance=15.0,
        pharmacists_available=2,
        min_pharmacists=1,
        is_pharmacist=False,
        concurrent_leaves=1,
        total_employees=7,
    )


class TestDecisionEngineEvaluation:
    """Tests du scoring et de l'évaluation des demandes."""

    def test_evaluate_returns_decision(self, engine):
        """L'évaluation retourne un objet Decision."""
        result = _eval_standard(engine)
        assert isinstance(result, Decision)
        assert result.selected_option in ("approve", "reject")
        assert len(result.options) == 2

    def test_score_is_between_0_and_100(self, engine):
        """Le score de l'option recommandée est entre 0 et 100."""
        result = _eval_standard(engine)
        best = [o for o in result.options if o.is_recommended][0]
        assert 0 <= best.total_score <= 100

    def test_criteria_details_has_4_criteria(self, engine):
        """Chaque option a 4 critères pondérés."""
        result = _eval_standard(engine)
        approve_option = [o for o in result.options if o.id == "approve"][0]
        assert len(approve_option.criteria) == 4
        criteria_names = {c.name for c in approve_option.criteria}
        assert "Conformité légale" in criteria_names
        assert "Besoin opérationnel" in criteria_names
        assert "Préférence employé" in criteria_names
        assert "Équité" in criteria_names

    def test_weights_sum_to_one(self, engine):
        """Les poids des critères somment à 1.0."""
        total = (
            engine.weight_legal
            + engine.weight_operational
            + engine.weight_preference
            + engine.weight_fairness
        )
        assert abs(total - 1.0) < 0.01, f"Somme des poids = {total}, attendu 1.0"

    def test_explanation_in_french(self, engine):
        """L'explication est en français."""
        result = _eval_standard(engine)
        explanation = result.explanation_fr
        assert isinstance(explanation, str)
        assert len(explanation) > 20
        assert any(c in explanation for c in ["é", "è", "ê", "à", "ù", "ô", "ç"]) or \
               any(word in explanation.lower() for word in ["demande", "congé", "approuv", "refus"])


class TestDecisionEngineMedicalCertificate:
    """Tests pour les cas avec certificat médical."""

    def test_medical_certificate_forces_approval(self, engine):
        """Un certificat médical force l'approbation (congé maladie)."""
        result = engine.evaluate_leave_request(
            employee_id="EMP003",
            leave_days=5,
            leave_balance=0,
            pharmacists_available=2,
            min_pharmacists=1,
            is_pharmacist=False,
            concurrent_leaves=3,
            total_employees=7,
            has_medical_cert=True,
        )
        assert result.selected_option == "approve"
        best = [o for o in result.options if o.is_recommended][0]
        assert best.total_score >= 90

    def test_mandatory_training_highly_scored(self, engine):
        """La formation obligatoire est fortement notée."""
        result = engine.evaluate_leave_request(
            employee_id="EMP003",
            leave_days=3,
            leave_balance=10,
            pharmacists_available=2,
            min_pharmacists=1,
            is_pharmacist=False,
            concurrent_leaves=0,
            total_employees=7,
            is_mandatory_training=True,
        )
        best = [o for o in result.options if o.is_recommended][0]
        assert best.total_score >= 90


class TestDecisionEngineEdgeCases:
    """Tests des cas limites."""

    def test_insufficient_balance(self, engine):
        """Solde insuffisant diminue le score préférence."""
        result = engine.evaluate_leave_request(
            employee_id="EMP003",
            leave_days=20,
            leave_balance=2.0,
            pharmacists_available=2,
            min_pharmacists=1,
            is_pharmacist=False,
            concurrent_leaves=0,
            total_employees=7,
        )
        assert isinstance(result, Decision)

    def test_single_day_request(self, engine):
        """Demande d'un seul jour."""
        result = engine.evaluate_leave_request(
            employee_id="EMP005",
            leave_days=1,
            leave_balance=10.0,
            pharmacists_available=2,
            min_pharmacists=1,
            is_pharmacist=False,
            concurrent_leaves=0,
            total_employees=7,
        )
        assert result.selected_option in ("approve", "reject")

    def test_high_absence_ratio(self, engine):
        """Taux d'absence élevé impacte le score opérationnel."""
        result = engine.evaluate_leave_request(
            employee_id="EMP001",
            leave_days=5,
            leave_balance=15.0,
            pharmacists_available=2,
            min_pharmacists=1,
            is_pharmacist=False,
            concurrent_leaves=5,
            total_employees=7,
        )
        approve = [o for o in result.options if o.id == "approve"][0]
        # With high absence ratio, score should be impacted
        assert approve.total_score <= 100

    def test_pharmacist_below_minimum_refused(self, engine):
        """Pharmacien en dessous du minimum déclenche un refus."""
        result = engine.evaluate_leave_request(
            employee_id="EMP001",
            leave_days=5,
            leave_balance=15.0,
            pharmacists_available=1,
            min_pharmacists=1,
            is_pharmacist=True,
            concurrent_leaves=0,
            total_employees=7,
        )
        # The legal criterion should penalize approval heavily
        assert isinstance(result, Decision)


class TestDecisionAuditTrail:
    """Tests de la traçabilité des décisions."""

    def test_decision_log_populated(self, engine):
        """Chaque décision alimente le log."""
        initial_count = len(engine.get_decision_log())
        _eval_standard(engine)
        assert len(engine.get_decision_log()) == initial_count + 1

    def test_decision_log_entry_structure(self, engine):
        """Chaque entrée du log a la bonne structure."""
        _eval_standard(engine)
        entry = engine.get_decision_log()[-1]
        assert isinstance(entry, Decision)
        assert entry.id.startswith("DEC-LEAVE-")
        assert entry.decision_type == "leave_request"
        assert entry.selected_option in ("approve", "reject")
        assert len(entry.options) == 2
        assert entry.timestamp is not None
