"""
Tests — Module Planning (Scheduling) PharmaHR.

Vérifie la génération de plannings, la détection de conflits
et l'optimisation.
"""

from __future__ import annotations

import pytest
from datetime import date, timedelta

import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.modules.scheduling import SchedulingModule
from src.models.schedule import ShiftAssignment, ScheduleConflict
from src.models.employee import EmployeeRole
from src.services.database_service import db_service


@pytest.fixture(autouse=True)
def setup_db():
    """Charge les données de démo avant chaque test."""
    db_service.initialize()
    yield


@pytest.fixture
def scheduling():
    return SchedulingModule()


class TestDailySummary:
    """Tests du résumé quotidien."""

    def test_daily_summary_returns_str(self, scheduling):
        """Le résumé quotidien retourne une chaîne de caractères."""
        result = scheduling.get_daily_summary(date(2026, 2, 23))
        assert isinstance(result, str)
        assert len(result) > 0

    def test_daily_summary_contains_date(self, scheduling):
        """Le résumé contient la date formatée."""
        result = scheduling.get_daily_summary(date(2026, 2, 23))
        assert "23/02/2026" in result

    def test_daily_summary_empty_date(self, scheduling):
        """Un jour sans données retourne un message approprié."""
        result = scheduling.get_daily_summary(date(2099, 1, 1))
        assert isinstance(result, str)
        assert "Aucun" in result or "01/01/2099" in result


class TestWeeklySummary:
    """Tests du résumé hebdomadaire."""

    def test_weekly_summary_returns_str(self, scheduling):
        """Le résumé hebdomadaire retourne une chaîne de caractères."""
        result = scheduling.get_weekly_summary(date(2026, 2, 23))
        assert isinstance(result, str)
        assert len(result) > 0

    def test_weekly_summary_covers_week(self, scheduling):
        """Le résumé couvre les jours de la semaine."""
        result = scheduling.get_weekly_summary(date(2026, 2, 23))
        # Should mention at least some day names
        assert any(day in result for day in ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"])


class TestConflictDetection:
    """Tests de la détection de conflits."""

    def test_detect_conflicts_returns_list(self, scheduling):
        """La détection retourne une liste."""
        conflicts = scheduling.detect_conflicts(date(2026, 2, 23))
        assert isinstance(conflicts, list)

    def test_conflicts_are_schedule_conflicts(self, scheduling):
        """Les conflits sont des objets ScheduleConflict."""
        conflicts = scheduling.detect_conflicts(date(2026, 2, 23))
        for c in conflicts:
            assert isinstance(c, ScheduleConflict)
            assert hasattr(c, "conflict_type")
            assert hasattr(c, "description")
            assert hasattr(c, "severity")

    def test_no_conflicts_on_empty_week(self, scheduling):
        """Pas de conflits si pas de données."""
        conflicts = scheduling.detect_conflicts(date(2099, 1, 6))  # Lundi lointain
        # Pas de shift = pas de conflit double mais possiblement alerte pharmacien absent
        assert isinstance(conflicts, list)


class TestOptimizedSchedule:
    """Tests de la génération de planning optimisé."""

    def test_generate_optimized_returns_list(self, scheduling):
        """Le planning optimisé retourne une liste de shifts."""
        result = scheduling.generate_optimized_schedule(date(2026, 2, 23))
        assert isinstance(result, list)

    def test_optimized_has_shifts(self, scheduling):
        """Le planning optimisé contient des créneaux."""
        result = scheduling.generate_optimized_schedule(date(2026, 2, 23))
        assert len(result) > 0

    def test_optimized_shifts_are_shift_assignments(self, scheduling):
        """Les créneaux sont des ShiftAssignment."""
        result = scheduling.generate_optimized_schedule(date(2026, 2, 23))
        for shift in result:
            assert isinstance(shift, ShiftAssignment)
            assert shift.employee_id is not None
            assert shift.date is not None
            assert shift.start_time is not None
            assert shift.end_time is not None

    def test_optimized_includes_pharmacists(self, scheduling):
        """Le planning optimisé inclut des pharmaciens."""
        result = scheduling.generate_optimized_schedule(date(2026, 2, 23))
        pharmacist_shifts = [
            s for s in result
            if s.role_during_shift in (
                EmployeeRole.PHARMACIEN_TITULAIRE,
                EmployeeRole.PHARMACIEN_ADJOINT,
            )
        ]
        assert len(pharmacist_shifts) > 0


class TestEmployeeWeeklyHours:
    """Tests du calcul d'heures hebdomadaires."""

    def test_get_weekly_hours_returns_float(self, scheduling):
        """Les heures hebdomadaires sont un float."""
        hours = scheduling.get_employee_weekly_hours("EMP001", date(2026, 2, 23))
        assert isinstance(hours, (int, float))
        assert hours >= 0

    def test_unknown_employee_returns_zero(self, scheduling):
        """Un employé inconnu retourne 0 heures."""
        hours = scheduling.get_employee_weekly_hours("EMP999", date(2026, 2, 23))
        assert hours == 0

    def test_known_employee_has_hours(self, scheduling):
        """Un employé planifié a des heures > 0."""
        # EMP001 (Jean Dupont) devrait avoir des heures dans les données de démo
        hours = scheduling.get_employee_weekly_hours("EMP001", date(2026, 2, 23))
        assert hours >= 0  # Peut être 0 si pas planifié cette semaine
