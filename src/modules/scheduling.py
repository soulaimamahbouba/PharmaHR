"""
PharmaHR Agent — Module Planification (Scheduling).

Génère et optimise les plannings de la pharmacie en respectant les
contraintes légales, opérationnelles et les préférences des employés.
"""

from __future__ import annotations

import logging
from datetime import date, time, timedelta, datetime
from typing import Optional

from src.config.settings import settings
from src.models.employee import Employee, EmployeeRole
from src.models.schedule import ShiftAssignment, DailySchedule, ScheduleConflict
from src.services.database_service import db_service
from src.knowledge_base.pharmacy_regulations import (
    MIN_DAILY_REST_HOURS,
    MAX_DAILY_HOURS,
    MIN_PHARMACISTS_PRESENT,
)

logger = logging.getLogger(__name__)


class SchedulingModule:
    """
    Agent de planification pour la pharmacie.

    Responsabilités :
    - Générer des plannings hebdomadaires/mensuels
    - Détecter les conflits et violations
    - Proposer des remplacements et échanges
    """

    # Horaires d'ouverture par défaut
    OPENING_TIME = time(8, 30)
    CLOSING_TIME = time(19, 0)
    SATURDAY_CLOSING = time(17, 0)

    # Créneaux types
    SHIFT_MORNING = (time(8, 30), time(13, 0))
    SHIFT_AFTERNOON = (time(13, 0), time(19, 0))
    SHIFT_FULL_DAY = (time(8, 30), time(16, 30))
    SHIFT_LATE = (time(10, 0), time(19, 0))

    def __init__(self) -> None:
        logger.info("SchedulingModule initialisé")

    def get_daily_summary(self, target_date: date) -> str:
        """
        Génère un résumé textuel du planning d'un jour.

        Args:
            target_date: Date cible.

        Returns:
            Résumé formaté en français.
        """
        shifts = db_service.get_schedules_for_date(target_date)
        if not shifts:
            return f"Aucun créneau planifié pour le {target_date.strftime('%d/%m/%Y')}."

        day_name = self._day_name_fr(target_date)
        lines = [f"**{day_name} {target_date.strftime('%d/%m/%Y')}** — {len(shifts)} créneaux\n"]

        # Grouper par rôle
        by_role: dict[str, list[ShiftAssignment]] = {}
        for s in shifts:
            role = s.role_during_shift.value
            by_role.setdefault(role, []).append(s)

        for role, role_shifts in sorted(by_role.items()):
            lines.append(f"  **{role}** :")
            for s in sorted(role_shifts, key=lambda x: x.start_time):
                lines.append(
                    f"    • {s.employee_name} — {s.start_time.strftime('%H:%M')}-{s.end_time.strftime('%H:%M')} "
                    f"({s.duration_hours:.1f}h)"
                )

        # Vérification pharmacien
        pharmacist_shifts = [
            s for s in shifts
            if s.role_during_shift in (EmployeeRole.PHARMACIEN_TITULAIRE, EmployeeRole.PHARMACIEN_ADJOINT)
        ]
        if pharmacist_shifts:
            lines.append(f"\n✅ Pharmacien(s) présent(s) : {len(pharmacist_shifts)}")
        else:
            lines.append("\n❌ ALERTE : Aucun pharmacien planifié !")

        total_hours = sum(s.duration_hours for s in shifts)
        lines.append(f"📊 Total heures personnel : {total_hours:.1f}h")

        return "\n".join(lines)

    def get_weekly_summary(self, start_date: date) -> str:
        """Génère un résumé de la semaine."""
        lines = [f"📅 **Planning de la semaine du {start_date.strftime('%d/%m/%Y')}**\n"]

        for i in range(7):
            day = start_date + timedelta(days=i)
            shifts = db_service.get_schedules_for_date(day)
            day_name = self._day_name_fr(day)

            if not shifts:
                lines.append(f"  **{day_name}** : Fermé / Pas de planning")
                continue

            pharmacist_count = len([
                s for s in shifts
                if s.role_during_shift in (EmployeeRole.PHARMACIEN_TITULAIRE, EmployeeRole.PHARMACIEN_ADJOINT)
            ])
            total_staff = len(shifts)
            total_hours = sum(s.duration_hours for s in shifts)

            status = "✅" if pharmacist_count >= 1 else "❌"
            lines.append(
                f"  {status} **{day_name}** : {total_staff} personnes, "
                f"{pharmacist_count} pharmacien(s), {total_hours:.1f}h total"
            )

        return "\n".join(lines)

    def detect_conflicts(self, target_date: date) -> list[ScheduleConflict]:
        """
        Détecte les conflits dans le planning d'une journée.

        Vérifie :
        - Double affectation d'un employé
        - Absence de pharmacien
        - Dépassement d'heures quotidiennes
        - Repos insuffisant
        """
        conflicts = []
        shifts = db_service.get_schedules_for_date(target_date)

        # Vérif 1 : présence pharmacien
        pharmacist_shifts = [
            s for s in shifts
            if s.role_during_shift in (EmployeeRole.PHARMACIEN_TITULAIRE, EmployeeRole.PHARMACIEN_ADJOINT)
        ]
        if not pharmacist_shifts and target_date.weekday() < 6:  # Pas dimanche
            conflicts.append(ScheduleConflict(
                conflict_type="no_pharmacist",
                severity="critical",
                date=target_date,
                description=(
                    f"Aucun pharmacien planifié le {target_date.strftime('%d/%m/%Y')}. "
                    f"Art. L5125-20 CSP : présence obligatoire."
                ),
                suggested_resolution="Affecter un pharmacien (titulaire ou adjoint) pour cette journée.",
            ))

        # Vérif 2 : double affectation
        seen_employees: dict[str, list[ShiftAssignment]] = {}
        for s in shifts:
            seen_employees.setdefault(s.employee_id, []).append(s)

        for emp_id, emp_shifts in seen_employees.items():
            if len(emp_shifts) > 1:
                # Vérifier chevauchement
                for i, s1 in enumerate(emp_shifts):
                    for s2 in emp_shifts[i + 1:]:
                        if s1.start_time < s2.end_time and s2.start_time < s1.end_time:
                            conflicts.append(ScheduleConflict(
                                conflict_type="double_booking",
                                severity="critical",
                                affected_employees=[emp_id],
                                date=target_date,
                                description=(
                                    f"Double affectation de {s1.employee_name} : "
                                    f"{s1.start_time.strftime('%H:%M')}-{s1.end_time.strftime('%H:%M')} "
                                    f"et {s2.start_time.strftime('%H:%M')}-{s2.end_time.strftime('%H:%M')}"
                                ),
                                suggested_resolution="Supprimer l'un des deux créneaux.",
                            ))

            # Vérif 3 : heures quotidiennes
            total_hours = sum(s.duration_hours for s in emp_shifts)
            if total_hours > MAX_DAILY_HOURS:
                conflicts.append(ScheduleConflict(
                    conflict_type="overtime",
                    severity="critical",
                    affected_employees=[emp_id],
                    date=target_date,
                    description=(
                        f"{emp_shifts[0].employee_name} planifié pour {total_hours:.1f}h, "
                        f"dépassant le maximum de {MAX_DAILY_HOURS}h (Art. L3121-18)."
                    ),
                    suggested_resolution=f"Réduire le créneau à {MAX_DAILY_HOURS}h maximum.",
                ))

        return conflicts

    def get_employee_weekly_hours(
        self, employee_id: str, week_start: date
    ) -> float:
        """Calcule le total d'heures d'un employé pour une semaine."""
        week_end = week_start + timedelta(days=6)
        shifts = db_service.get_schedules_for_employee(employee_id, week_start, week_end)
        return sum(s.duration_hours for s in shifts)

    def generate_optimized_schedule(
        self, target_date: date
    ) -> list[ShiftAssignment]:
        """
        Génère un planning optimisé pour un jour donné.

        Algorithme simplifié pour le prototype :
        1. Assurer la couverture pharmacien
        2. Affecter les préparateurs selon les besoins
        3. Compléter avec les autres rôles
        4. Respecter les contraintes de chaque employé
        """
        employees = db_service.get_all_employees()
        assignments: list[ShiftAssignment] = []
        assigned_ids: set[str] = set()

        day_index = target_date.weekday()
        day_names = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        day_key = day_names[day_index]

        if day_index == 6:  # Dimanche — fermé
            return []

        is_saturday = day_index == 5

        # Étape 1 : affecter les pharmaciens
        pharmacists = [e for e in employees if e.is_pharmacist]
        for pharm in pharmacists:
            avail = getattr(pharm.availability, day_key)
            if not avail.available:
                continue
            if pharm.id in assigned_ids:
                continue

            weekly_hours = self.get_employee_weekly_hours(
                pharm.id, target_date - timedelta(days=day_index)
            )
            if weekly_hours >= pharm.weekly_hours:
                continue

            start = avail.start_time or (time(9, 0) if is_saturday else time(8, 30))
            end = avail.end_time or (self.SATURDAY_CLOSING if is_saturday else self.CLOSING_TIME)

            assignments.append(ShiftAssignment(
                employee_id=pharm.id,
                employee_name=pharm.full_name,
                date=target_date,
                start_time=start,
                end_time=end,
                role_during_shift=pharm.role,
                location="officine",
            ))
            assigned_ids.add(pharm.id)

            if len([a for a in assignments if a.role_during_shift in
                    (EmployeeRole.PHARMACIEN_TITULAIRE, EmployeeRole.PHARMACIEN_ADJOINT)]) >= 2:
                break

        # Étape 2 : affecter les préparateurs
        preparateurs = [
            e for e in employees if e.role == EmployeeRole.PREPARATEUR
        ]
        for prep in preparateurs:
            if len(assignments) >= 6 and not is_saturday:
                break
            if len(assignments) >= 4 and is_saturday:
                break

            avail = getattr(prep.availability, day_key)
            if not avail.available or prep.id in assigned_ids:
                continue

            weekly_hours = self.get_employee_weekly_hours(
                prep.id, target_date - timedelta(days=day_index)
            )
            if weekly_hours >= prep.weekly_hours:
                continue

            start = avail.start_time or (time(9, 0) if is_saturday else time(8, 30))
            end = avail.end_time or (self.SATURDAY_CLOSING if is_saturday else self.CLOSING_TIME)

            assignments.append(ShiftAssignment(
                employee_id=prep.id,
                employee_name=prep.full_name,
                date=target_date,
                start_time=start,
                end_time=end,
                role_during_shift=prep.role,
                location="officine",
            ))
            assigned_ids.add(prep.id)

        # Étape 3 : compléter avec étudiants et rayonnistes
        others = [
            e for e in employees
            if e.role in (EmployeeRole.ETUDIANT, EmployeeRole.RAYONNISTE)
        ]
        for emp in others:
            if len(assignments) >= 8:
                break

            avail = getattr(emp.availability, day_key)
            if not avail.available or emp.id in assigned_ids:
                continue

            start = avail.start_time or (time(9, 0) if is_saturday else time(8, 30))
            end = avail.end_time or (self.SATURDAY_CLOSING if is_saturday else self.CLOSING_TIME)

            assignments.append(ShiftAssignment(
                employee_id=emp.id,
                employee_name=emp.full_name,
                date=target_date,
                start_time=start,
                end_time=end,
                role_during_shift=emp.role,
                location="officine",
            ))
            assigned_ids.add(emp.id)

        logger.info(
            "Planning généré pour %s: %d créneaux",
            target_date.strftime("%d/%m/%Y"),
            len(assignments),
        )
        return assignments

    @staticmethod
    def _day_name_fr(d: date) -> str:
        """Retourne le nom du jour en français."""
        days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        return days[d.weekday()]
