"""
PharmaHR Agent — Module Prévision (Forecasting).

Analyse les données historiques et les tendances saisonnières pour prévoir
les besoins en personnel de la pharmacie.
"""

from __future__ import annotations

import logging
import math
from datetime import date, timedelta
from typing import Optional

from src.models.employee import Employee, EmployeeRole
from src.services.database_service import db_service

logger = logging.getLogger(__name__)

# ─────────────────────────── Coefficients saisonniers ────────────────────────
# Multiplicateurs d'activité par mois (1.0 = activité normale)
SEASONAL_COEFFICIENTS: dict[int, float] = {
    1: 1.25,   # Janvier — Grippe & gastro, forte affluence
    2: 1.15,   # Février — Fin d'épidémies hivernales
    3: 1.05,   # Mars — Allergies printanières début
    4: 1.10,   # Avril — Allergies en pleine saison
    5: 1.00,   # Mai — Activité normale (jours fériés)
    6: 0.95,   # Juin — Pré-vacances
    7: 0.85,   # Juillet — Vacances, baisse d'affluence
    8: 0.80,   # Août — Creux estival
    9: 1.05,   # Septembre — Reprise, rentrée
    10: 1.10,  # Octobre — Rhumes, début saison grippale
    11: 1.20,  # Novembre — Forte affluence, vaccinations grippe
    12: 1.15,  # Décembre — Saison hivernale, fêtes
}

# Jour de la semaine : coefficient (0=Lundi)
DAY_COEFFICIENTS: dict[int, float] = {
    0: 1.10,  # Lundi — Post week-end
    1: 1.00,  # Mardi
    2: 1.00,  # Mercredi
    3: 1.05,  # Jeudi
    4: 1.10,  # Vendredi — Avant week-end
    5: 1.15,  # Samedi — Forte affluence
    6: 0.00,  # Dimanche — Fermé (sauf garde)
}


class ForecastingModule:
    """
    Agent de prévision des besoins en personnel.

    Utilise des heuristiques saisonnières et les données historiques
    pour estimer les besoins de la pharmacie en ETP.
    """

    # Paramètres de base de la pharmacie (configurable)
    BASE_DAILY_STAFF: int = 5         # Effectif de base par jour
    BASE_PHARMACIST_NEED: int = 2     # Besoin minimum pharmaciens
    HOURS_PER_DAY: float = 8.0        # Heures standard par ETP/jour

    def __init__(self) -> None:
        logger.info("ForecastingModule initialisé")

    def generate_forecast(
        self,
        start_date: date,
        days: int = 7,
    ) -> dict:
        """
        Génère une prévision d'effectifs sur une période donnée.

        Args:
            start_date: Date de début de la prévision.
            days: Nombre de jours à prévoir (par défaut 7).

        Returns:
            Dictionnaire avec prévisions quotidiennes et résumé.
        """
        daily_forecasts = []
        total_hours_needed = 0.0

        for i in range(days):
            current_date = start_date + timedelta(days=i)
            forecast = self._forecast_day(current_date)
            daily_forecasts.append(forecast)
            total_hours_needed += forecast["total_hours_needed"]

        # Résumé de la période
        avg_staff = sum(f["staff_needed"] for f in daily_forecasts) / max(len(daily_forecasts), 1)
        peak_day = max(daily_forecasts, key=lambda f: f["staff_needed"])
        low_day = min(daily_forecasts, key=lambda f: f["staff_needed"] if f["staff_needed"] > 0 else 99)

        # Analyser les absences prévues sur la période
        leave_impact = self._analyze_leave_impact(start_date, days)

        return {
            "period": {
                "start": start_date.isoformat(),
                "end": (start_date + timedelta(days=days - 1)).isoformat(),
                "days": days,
            },
            "summary": {
                "avg_staff_needed": round(avg_staff, 1),
                "total_hours_needed": round(total_hours_needed, 1),
                "peak_day": peak_day["date"],
                "peak_staff": peak_day["staff_needed"],
                "low_day": low_day["date"],
                "low_staff": low_day["staff_needed"],
            },
            "daily_forecasts": daily_forecasts,
            "leave_impact": leave_impact,
            "recommendations": self._generate_recommendations(daily_forecasts, leave_impact),
        }

    def _forecast_day(self, target_date: date) -> dict:
        """Prévision pour un jour spécifique."""
        month_coeff = SEASONAL_COEFFICIENTS.get(target_date.month, 1.0)
        day_coeff = DAY_COEFFICIENTS.get(target_date.weekday(), 1.0)

        # Événements spéciaux
        special_coeff = self._get_special_event_coefficient(target_date)

        # Coefficient combiné
        combined_coeff = month_coeff * day_coeff * special_coeff

        # Calcul des besoins
        if day_coeff == 0:  # Dimanche
            return {
                "date": target_date.isoformat(),
                "day_name": self._day_name_fr(target_date.weekday()),
                "staff_needed": 0,
                "pharmacists_needed": 0,
                "total_hours_needed": 0,
                "activity_level": "fermé",
                "coefficient": 0,
                "alerts": [],
            }

        staff_needed = math.ceil(self.BASE_DAILY_STAFF * combined_coeff)
        pharmacists_needed = max(
            self.BASE_PHARMACIST_NEED,
            math.ceil(self.BASE_PHARMACIST_NEED * month_coeff),
        )
        total_hours = staff_needed * self.HOURS_PER_DAY

        # Niveau d'activité
        if combined_coeff >= 1.2:
            activity_level = "élevé"
        elif combined_coeff >= 0.9:
            activity_level = "normal"
        else:
            activity_level = "faible"

        alerts = []
        if combined_coeff >= 1.2:
            alerts.append(f"📈 Forte affluence prévue (coefficient {combined_coeff:.2f})")
        if special_coeff > 1.0:
            alerts.append("🎯 Événement spécial détecté — Renforcement recommandé")

        return {
            "date": target_date.isoformat(),
            "day_name": self._day_name_fr(target_date.weekday()),
            "staff_needed": staff_needed,
            "pharmacists_needed": pharmacists_needed,
            "total_hours_needed": round(total_hours, 1),
            "activity_level": activity_level,
            "coefficient": round(combined_coeff, 2),
            "alerts": alerts,
        }

    def _get_special_event_coefficient(self, target_date: date) -> float:
        """Coefficient pour des événements spéciaux ou jours fériés proches."""
        # Jours fériés français (approximatifs)
        holidays = [
            (1, 1),    # Nouvel An
            (5, 1),    # Fête du Travail
            (5, 8),    # Victoire 1945
            (7, 14),   # Fête Nationale
            (8, 15),   # Assomption
            (11, 1),   # Toussaint
            (11, 11),  # Armistice
            (12, 25),  # Noël
        ]

        # Veille de jour férié = affluence accrue
        for month, day in holidays:
            try:
                holiday = date(target_date.year, month, day)
                diff = (holiday - target_date).days
                if diff == 1:  # Veille
                    return 1.15
                if diff == 0:  # Jour férié
                    return 0.5  # Possible garde
            except ValueError:
                continue

        # Saison de vaccination grippe (Octobre-Novembre)
        if target_date.month in (10, 11) and target_date.day <= 15:
            return 1.10

        return 1.0

    def _analyze_leave_impact(self, start_date: date, days: int) -> dict:
        """Analyse l'impact des absences prévues sur la période."""
        leaves = db_service.get_all_leave_requests()
        employees = {e.id: e for e in db_service.get_all_employees()}
        end_date = start_date + timedelta(days=days - 1)

        overlapping_leaves = []
        pharmacist_absences = 0
        total_absent_days = 0

        for leave in leaves:
            if leave.status.value != "approved":
                continue
            # Vérifier le chevauchement
            if leave.start_date <= end_date and leave.end_date >= start_date:
                emp = employees.get(leave.employee_id)
                overlap_start = max(leave.start_date, start_date)
                overlap_end = min(leave.end_date, end_date)
                overlap_days = (overlap_end - overlap_start).days + 1

                overlapping_leaves.append({
                    "employee": emp.full_name if emp else leave.employee_id,
                    "role": emp.role.value if emp else "inconnu",
                    "type": leave.leave_type.value,
                    "days": overlap_days,
                    "start": overlap_start.isoformat(),
                    "end": overlap_end.isoformat(),
                })

                total_absent_days += overlap_days
                if emp and emp.is_pharmacist:
                    pharmacist_absences += overlap_days

        return {
            "total_absent_days": total_absent_days,
            "pharmacist_absent_days": pharmacist_absences,
            "overlapping_leaves": overlapping_leaves,
            "staffing_risk": (
                "élevé" if pharmacist_absences > 2 or total_absent_days > days
                else "modéré" if total_absent_days > days / 2
                else "faible"
            ),
        }

    def _generate_recommendations(
        self,
        forecasts: list[dict],
        leave_impact: dict,
    ) -> list[str]:
        """Génère des recommandations basées sur les prévisions."""
        recs = []

        # Jours à forte affluence
        high_days = [f for f in forecasts if f.get("activity_level") == "élevé"]
        if high_days:
            days_str = ", ".join(f["day_name"] for f in high_days)
            recs.append(
                f"📈 **Renforcement recommandé** les {days_str} "
                f"(activité élevée prévue)."
            )

        # Impact des absences
        if leave_impact["staffing_risk"] == "élevé":
            recs.append(
                "🚨 **Risque de sous-effectif élevé** : "
                f"{leave_impact['total_absent_days']} jours d'absence "
                f"dont {leave_impact['pharmacist_absent_days']} jours pharmacien. "
                "Envisager un remplacement."
            )
        elif leave_impact["staffing_risk"] == "modéré":
            recs.append(
                "⚠️ **Risque modéré de sous-effectif** : "
                "Ajuster les plannings pour compenser les absences."
            )

        # Weekend
        saturday = next((f for f in forecasts if f.get("day_name") == "Samedi"), None)
        if saturday and saturday["staff_needed"] > 5:
            recs.append(
                f"📅 **Samedi chargé** : {saturday['staff_needed']} employés nécessaires."
            )

        if not recs:
            recs.append(
                "✅ **Période stable** : Aucun ajustement particulier nécessaire."
            )

        return recs

    def get_monthly_outlook(self, target_month: int, target_year: int) -> dict:
        """
        Résumé prévisionnel pour un mois complet.

        Args:
            target_month: Mois (1-12).
            target_year: Année.

        Returns:
            Prévision mensuelle avec besoins totaux et tendances.
        """
        start = date(target_year, target_month, 1)
        if target_month == 12:
            end = date(target_year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(target_year, target_month + 1, 1) - timedelta(days=1)

        days_in_month = (end - start).days + 1
        coeff = SEASONAL_COEFFICIENTS.get(target_month, 1.0)

        working_days = sum(
            1 for i in range(days_in_month)
            if (start + timedelta(days=i)).weekday() < 6
        )

        return {
            "month": target_month,
            "year": target_year,
            "month_name": self._month_name_fr(target_month),
            "days_in_month": days_in_month,
            "working_days": working_days,
            "seasonal_coefficient": coeff,
            "activity_trend": (
                "hausse" if coeff > 1.1
                else "baisse" if coeff < 0.9
                else "stable"
            ),
            "estimated_total_hours": round(
                working_days * self.BASE_DAILY_STAFF * self.HOURS_PER_DAY * coeff, 1
            ),
            "estimated_etp_needed": round(
                self.BASE_DAILY_STAFF * coeff, 1
            ),
            "key_events": self._get_month_events(target_month),
        }

    def _get_month_events(self, month: int) -> list[str]:
        """Événements clés à prévoir pour un mois donné."""
        events: dict[int, list[str]] = {
            1: ["Épidémie de grippe", "Gastro-entérites", "Renouvellements de début d'année"],
            2: ["Fin de saison grippale", "Journée mondiale du cancer (04/02)"],
            3: ["Début des allergies printanières", "Journée mondiale du rein (09/03)"],
            4: ["Pic des allergies", "Semaine de la vaccination"],
            5: ["Jours fériés (1er Mai, 8 Mai, Ascension)"],
            6: ["Préparation des ordonnances de vacances", "Protection solaire"],
            7: ["Creux estival", "Pharmacie de garde possibles"],
            8: ["Très faible affluence", "Préparation de rentrée"],
            9: ["Rentrée scolaire", "Renouvellement des traitements"],
            10: ["Début campagne vaccination grippe", "Rhumes et refroidissements"],
            11: ["Pleine campagne vaccination", "Forte affluence automnale"],
            12: ["Fêtes de fin d'année", "Traitements hivernaux"],
        }
        return events.get(month, [])

    @staticmethod
    def _day_name_fr(weekday: int) -> str:
        """Retourne le nom du jour en français."""
        names = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        return names[weekday] if 0 <= weekday < 7 else "?"

    @staticmethod
    def _month_name_fr(month: int) -> str:
        """Retourne le nom du mois en français."""
        names = [
            "", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
        ]
        return names[month] if 1 <= month <= 12 else "?"
