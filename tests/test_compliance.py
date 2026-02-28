"""
Tests — Module Conformité PharmaHR.

Vérifie les vérifications réglementaires : pharmacien,
heures de travail, diplômes, DPC.
"""

from __future__ import annotations

import pytest
from datetime import date, timedelta

import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.modules.compliance import ComplianceModule
from src.models.compliance import ComplianceStatus, ComplianceCheckType
from src.services.database_service import db_service


@pytest.fixture(autouse=True)
def setup_db():
    """Charge les données de démo avant chaque test."""
    db_service.initialize()
    yield


@pytest.fixture
def compliance():
    return ComplianceModule()


class TestFullComplianceCheck:
    """Tests de l'audit complet."""

    def test_run_full_check_returns_report(self, compliance):
        """L'audit complet retourne un rapport structuré."""
        report = compliance.run_full_check()
        assert report is not None
        assert hasattr(report, "checks")
        assert hasattr(report, "overall_score")
        assert hasattr(report, "summary")
        assert len(report.checks) > 0

    def test_score_between_0_and_100(self, compliance):
        """Le score global est entre 0 et 100."""
        report = compliance.run_full_check()
        assert 0 <= report.overall_score <= 100

    def test_summary_is_generated(self, compliance):
        """Le résumé textuel est généré."""
        report = compliance.run_full_check()
        assert isinstance(report.summary, str)
        assert len(report.summary) > 0

    def test_checks_have_valid_status(self, compliance):
        """Chaque vérification a un statut valide."""
        report = compliance.run_full_check()
        for check in report.checks:
            assert check.status in (
                ComplianceStatus.PASS,
                ComplianceStatus.FAIL,
                ComplianceStatus.WARNING,
            )

    def test_checks_have_regulation_reference(self, compliance):
        """Chaque vérification référence une réglementation."""
        report = compliance.run_full_check()
        for check in report.checks:
            assert check.regulation_reference is not None
            assert len(check.regulation_reference) > 0


class TestPharmacistPresence:
    """Tests de la vérification de présence pharmacien."""

    def test_pharmacist_check_returns_check(self, compliance):
        """La vérification retourne un ComplianceCheck."""
        result = compliance.check_pharmacist_presence(date.today())
        assert result.check_type == ComplianceCheckType.PHARMACIST_PRESENCE

    def test_sunday_is_closed(self, compliance):
        """Le dimanche est considéré comme fermé."""
        # Trouver le prochain dimanche
        today = date.today()
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0:
            days_until_sunday = 7
        sunday = today + timedelta(days=days_until_sunday)

        result = compliance.check_pharmacist_presence(sunday)
        assert result.status == ComplianceStatus.PASS
        assert "dimanche" in result.details.lower() or "fermé" in result.details.lower()


class TestWeeklyHours:
    """Tests de la vérification des heures hebdomadaires."""

    def test_weekly_hours_check_returns_list(self, compliance):
        """La vérification retourne une liste de checks."""
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        checks = compliance.check_weekly_hours(week_start)
        assert isinstance(checks, list)

    def test_all_employees_checked(self, compliance):
        """Tous les employés sont vérifiés."""
        employees = db_service.get_all_employees()
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        checks = compliance.check_weekly_hours(week_start)
        # Au moins autant de checks que d'employés
        assert len(checks) >= len(employees)


class TestDiplomaValidity:
    """Tests de la vérification des diplômes."""

    def test_diploma_check_returns_list(self, compliance):
        """La vérification retourne une liste de checks."""
        checks = compliance.check_diploma_validity()
        assert isinstance(checks, list)
        assert len(checks) > 0

    def test_pharmacists_checked_for_diploma(self, compliance):
        """Les pharmaciens sont vérifiés pour leur diplôme."""
        checks = compliance.check_diploma_validity()
        pharmacist_checks = [
            c for c in checks
            if c.check_type == ComplianceCheckType.DIPLOMA_VALIDITY
        ]
        assert len(pharmacist_checks) > 0


class TestDPCCompliance:
    """Tests de la vérification DPC."""

    def test_dpc_check_returns_list(self, compliance):
        """La vérification DPC retourne une liste."""
        checks = compliance.check_dpc_compliance()
        assert isinstance(checks, list)

    def test_dpc_checks_reference_csp(self, compliance):
        """Les vérifications DPC référencent le CSP."""
        checks = compliance.check_dpc_compliance()
        for check in checks:
            assert "CSP" in check.regulation_reference or "csp" in check.regulation_reference.lower()


class TestControlledSubstances:
    """Tests de la vérification substances contrôlées."""

    def test_controlled_substances_check(self, compliance):
        """La vérification retourne un check."""
        result = compliance.check_controlled_substances_staff()
        assert result.check_type == ComplianceCheckType.CONTROLLED_SUBSTANCES

    def test_with_pharmacists_passes(self, compliance):
        """Avec des pharmaciens dans l'équipe, la vérification passe."""
        employees = db_service.get_all_employees()
        pharmacists = [e for e in employees if e.is_pharmacist]
        assert len(pharmacists) > 0  # Données de démo

        result = compliance.check_controlled_substances_staff()
        assert result.status == ComplianceStatus.PASS
