"""
PharmaHR Agent — Module Conformité (Compliance).

Vérifie en continu la conformité réglementaire de la pharmacie :
- Code du travail (heures, repos, congés)
- Code de la santé publique (pharmacien, qualifications)
- DPC et certifications
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Optional

from src.models.compliance import (
    ComplianceCheck,
    ComplianceCheckType,
    ComplianceReport,
    ComplianceStatus,
)
from src.models.employee import Employee, EmployeeRole
from src.services.database_service import db_service
from src.config.settings import settings
from src.knowledge_base.pharmacy_regulations import (
    MAX_DAILY_HOURS,
    MAX_WEEKLY_HOURS_LEGAL,
    MIN_DAILY_REST_HOURS,
    MIN_PHARMACISTS_PRESENT,
    DPC_CYCLE_YEARS,
)

logger = logging.getLogger(__name__)


class ComplianceModule:
    """
    Agent de conformité réglementaire.

    Exécute des vérifications systématiques et produit des rapports
    avec recommandations d'actions correctives.
    """

    def __init__(self) -> None:
        logger.info("ComplianceModule initialisé")

    def run_full_check(self) -> ComplianceReport:
        """
        Exécute toutes les vérifications de conformité.

        Returns:
            ComplianceReport complet avec score et détails.
        """
        report = ComplianceReport()
        today = date.today()

        # 1. Vérifier la présence pharmacien (aujourd'hui)
        report.checks.append(self.check_pharmacist_presence(today))

        # 2. Vérifier les heures de travail (semaine en cours)
        week_start = today - timedelta(days=today.weekday())
        hours_checks = self.check_weekly_hours(week_start)
        report.checks.extend(hours_checks)

        # 3. Vérifier les diplômes
        diploma_checks = self.check_diploma_validity()
        report.checks.extend(diploma_checks)

        # 4. Vérifier les certifications DPC
        dpc_checks = self.check_dpc_compliance()
        report.checks.extend(dpc_checks)

        # 5. Vérifier les qualifications substances contrôlées
        report.checks.append(self.check_controlled_substances_staff())

        # Calculer le score global
        report.compute_score()

        # Générer le résumé
        report.summary = self._generate_summary(report)

        # Stocker les résultats
        for check in report.checks:
            db_service.add_compliance_check(check)

        logger.info(
            "Vérification complète terminée — Score: %.1f/100, Critiques: %d, Avertissements: %d",
            report.overall_score,
            report.critical_issues,
            report.warnings,
        )
        return report

    def check_pharmacist_presence(self, target_date: date) -> ComplianceCheck:
        """Vérifie qu'au moins un pharmacien est planifié pour la date."""
        shifts = db_service.get_schedules_for_date(target_date)
        pharmacist_shifts = [
            s for s in shifts
            if s.role_during_shift in (
                EmployeeRole.PHARMACIEN_TITULAIRE,
                EmployeeRole.PHARMACIEN_ADJOINT,
            )
        ]

        if target_date.weekday() == 6:  # Dimanche
            return ComplianceCheck(
                check_type=ComplianceCheckType.PHARMACIST_PRESENCE,
                status=ComplianceStatus.PASS,
                details=f"Dimanche {target_date.strftime('%d/%m/%Y')} — Pharmacie fermée.",
                regulation_reference="Art. L5125-20 CSP",
            )

        if len(pharmacist_shifts) >= MIN_PHARMACISTS_PRESENT:
            names = ", ".join(s.employee_name for s in pharmacist_shifts)
            return ComplianceCheck(
                check_type=ComplianceCheckType.PHARMACIST_PRESENCE,
                status=ComplianceStatus.PASS,
                details=(
                    f"✅ {len(pharmacist_shifts)} pharmacien(s) planifié(s) le "
                    f"{target_date.strftime('%d/%m/%Y')} : {names}"
                ),
                regulation_reference="Art. L5125-20 CSP",
            )
        else:
            return ComplianceCheck(
                check_type=ComplianceCheckType.PHARMACIST_PRESENCE,
                status=ComplianceStatus.FAIL,
                details=(
                    f"❌ Aucun pharmacien planifié le {target_date.strftime('%d/%m/%Y')}. "
                    f"La présence d'au moins {MIN_PHARMACISTS_PRESENT} pharmacien est obligatoire."
                ),
                regulation_reference="Art. L5125-20 CSP — Présence obligatoire d'un pharmacien",
                remediation_actions=[
                    "Affecter un pharmacien (titulaire ou adjoint) à cette journée",
                    "Contacter un pharmacien remplaçant si nécessaire",
                ],
                is_blocking=True,
            )

    def check_weekly_hours(self, week_start: date) -> list[ComplianceCheck]:
        """Vérifie les heures hebdomadaires de tous les employés."""
        checks = []
        employees = db_service.get_all_employees()
        week_end = week_start + timedelta(days=6)

        for emp in employees:
            shifts = db_service.get_schedules_for_employee(
                emp.id, week_start, week_end
            )
            total_hours = sum(s.duration_hours for s in shifts)

            max_hours = (
                emp.weekly_hours
                if emp.contract_type.value == "CDI"
                else MAX_WEEKLY_HOURS_LEGAL
            )

            if total_hours > max_hours * 1.1:  # Dépassement > 10%
                checks.append(ComplianceCheck(
                    check_type=ComplianceCheckType.WORK_HOURS_LIMIT,
                    status=ComplianceStatus.FAIL,
                    details=(
                        f"❌ {emp.full_name} : {total_hours:.1f}h planifiées "
                        f"(max contractuel : {max_hours}h). "
                        f"Dépassement de {total_hours - max_hours:.1f}h."
                    ),
                    affected_employees=[emp.id],
                    regulation_reference="Art. L3121-27 Code du travail",
                    remediation_actions=[
                        f"Réduire les heures de {emp.full_name} de {total_hours - max_hours:.1f}h",
                        "Réaffecter certains créneaux à un autre employé",
                    ],
                ))
            elif total_hours > max_hours:  # Léger dépassement
                checks.append(ComplianceCheck(
                    check_type=ComplianceCheckType.WORK_HOURS_LIMIT,
                    status=ComplianceStatus.WARNING,
                    details=(
                        f"⚠️ {emp.full_name} : {total_hours:.1f}h planifiées "
                        f"(max contractuel : {max_hours}h). "
                        f"Léger dépassement de {total_hours - max_hours:.1f}h."
                    ),
                    affected_employees=[emp.id],
                    regulation_reference="Art. L3121-27 Code du travail",
                ))
            else:
                checks.append(ComplianceCheck(
                    check_type=ComplianceCheckType.WORK_HOURS_LIMIT,
                    status=ComplianceStatus.PASS,
                    details=(
                        f"✅ {emp.full_name} : {total_hours:.1f}h / {max_hours}h"
                    ),
                    affected_employees=[emp.id],
                    regulation_reference="Art. L3121-27 Code du travail",
                ))

        return checks

    def check_diploma_validity(self) -> list[ComplianceCheck]:
        """Vérifie la validité des diplômes de tous les employés."""
        checks = []
        employees = db_service.get_all_employees()

        for emp in employees:
            if emp.role in (EmployeeRole.PHARMACIEN_TITULAIRE, EmployeeRole.PHARMACIEN_ADJOINT):
                has_pharmacy_diploma = any(
                    "pharmacie" in d.name.lower() or "docteur" in d.name.lower()
                    for d in emp.diplomas
                )
                if has_pharmacy_diploma:
                    checks.append(ComplianceCheck(
                        check_type=ComplianceCheckType.DIPLOMA_VALIDITY,
                        status=ComplianceStatus.PASS,
                        details=f"✅ {emp.full_name} — Diplôme de pharmacie valide.",
                        affected_employees=[emp.id],
                        regulation_reference="Art. L4221-1 CSP",
                    ))
                else:
                    checks.append(ComplianceCheck(
                        check_type=ComplianceCheckType.DIPLOMA_VALIDITY,
                        status=ComplianceStatus.FAIL,
                        details=(
                            f"❌ {emp.full_name} — Aucun diplôme de pharmacie trouvé. "
                            f"Rôle actuel : {emp.role.value}"
                        ),
                        affected_employees=[emp.id],
                        regulation_reference="Art. L4221-1 CSP",
                        remediation_actions=[
                            "Vérifier et mettre à jour le dossier du diplôme",
                            "Si non diplômé, réaffecter à un rôle approprié",
                        ],
                        is_blocking=True,
                    ))

            elif emp.role == EmployeeRole.PREPARATEUR:
                has_bp = any(
                    "bp" in d.name.lower() or "préparateur" in d.name.lower() or "deust" in d.name.lower()
                    for d in emp.diplomas
                )
                status = ComplianceStatus.PASS if has_bp else ComplianceStatus.FAIL
                checks.append(ComplianceCheck(
                    check_type=ComplianceCheckType.DIPLOMA_VALIDITY,
                    status=status,
                    details=(
                        f"{'✅' if has_bp else '❌'} {emp.full_name} — "
                        f"{'BP/DEUST Préparateur valide' if has_bp else 'BP Préparateur non trouvé'}"
                    ),
                    affected_employees=[emp.id],
                    regulation_reference="Art. L4241-1 CSP",
                    remediation_actions=[] if has_bp else [
                        "Vérifier le dossier du diplôme",
                    ],
                ))

        return checks

    def check_dpc_compliance(self) -> list[ComplianceCheck]:
        """Vérifie la conformité DPC de tous les professionnels de santé."""
        checks = []
        employees = db_service.get_all_employees()
        today = date.today()

        for emp in employees:
            if not emp.is_pharmacist and emp.role != EmployeeRole.PREPARATEUR:
                continue

            # Vérifier les certifications qui expirent bientôt
            expiring = emp.expiring_certifications
            expired = emp.expired_certifications

            if expired:
                names = ", ".join(c.name for c in expired)
                checks.append(ComplianceCheck(
                    check_type=ComplianceCheckType.CERTIFICATION_DPC,
                    status=ComplianceStatus.FAIL,
                    details=f"❌ {emp.full_name} — Certification(s) expirée(s) : {names}",
                    affected_employees=[emp.id],
                    regulation_reference="Art. R4021-1 CSP — DPC obligatoire",
                    remediation_actions=[
                        f"Inscrire {emp.full_name} à une formation DPC de renouvellement",
                        "Contacter l'ANDPC pour les options de formation",
                    ],
                ))
            elif expiring:
                names_days = ", ".join(
                    f"{c.name} (expire dans {c.days_until_expiry}j)" for c in expiring
                )
                checks.append(ComplianceCheck(
                    check_type=ComplianceCheckType.CERTIFICATION_DPC,
                    status=ComplianceStatus.WARNING,
                    details=(
                        f"⚠️ {emp.full_name} — Certification(s) expirant bientôt : {names_days}"
                    ),
                    affected_employees=[emp.id],
                    regulation_reference="Art. R4021-1 CSP — DPC obligatoire",
                    remediation_actions=[
                        f"Planifier le renouvellement de la certification de {emp.full_name}",
                    ],
                ))
            else:
                dpc_certs = [c for c in emp.certifications if c.dpc_compliant]
                if dpc_certs:
                    checks.append(ComplianceCheck(
                        check_type=ComplianceCheckType.CERTIFICATION_DPC,
                        status=ComplianceStatus.PASS,
                        details=f"✅ {emp.full_name} — DPC à jour ({len(dpc_certs)} certification(s)).",
                        affected_employees=[emp.id],
                        regulation_reference="Art. R4021-1 CSP",
                    ))
                elif emp.is_pharmacist:
                    checks.append(ComplianceCheck(
                        check_type=ComplianceCheckType.CERTIFICATION_DPC,
                        status=ComplianceStatus.WARNING,
                        details=(
                            f"⚠️ {emp.full_name} — Aucune certification DPC enregistrée. "
                            f"Le DPC est obligatoire pour les pharmaciens."
                        ),
                        affected_employees=[emp.id],
                        regulation_reference="Art. R4021-1 CSP",
                        remediation_actions=[
                            "Vérifier le dossier DPC de l'employé",
                            "Inscrire à une formation DPC si nécessaire",
                        ],
                    ))

        return checks

    def check_controlled_substances_staff(self) -> ComplianceCheck:
        """Vérifie que le personnel habilité aux substances contrôlées est qualifié."""
        employees = db_service.get_all_employees()
        qualified = [e for e in employees if e.can_handle_controlled_substances]
        pharmacists = [e for e in employees if e.is_pharmacist]

        if not pharmacists:
            return ComplianceCheck(
                check_type=ComplianceCheckType.CONTROLLED_SUBSTANCES,
                status=ComplianceStatus.FAIL,
                details=(
                    "❌ Aucun pharmacien actif. Les substances contrôlées ne peuvent "
                    "être manipulées qu'en présence d'un pharmacien."
                ),
                regulation_reference="Art. R5132-1 CSP",
                is_blocking=True,
            )

        return ComplianceCheck(
            check_type=ComplianceCheckType.CONTROLLED_SUBSTANCES,
            status=ComplianceStatus.PASS,
            details=(
                f"✅ {len(qualified)} employé(s) habilité(s) à manipuler les substances "
                f"contrôlées, dont {len(pharmacists)} pharmacien(s)."
            ),
            regulation_reference="Art. R5132-1 CSP",
        )

    def _generate_summary(self, report: ComplianceReport) -> str:
        """Génère un résumé textuel du rapport de conformité."""
        lines = [
            f"📊 **Rapport de Conformité — {datetime.now().strftime('%d/%m/%Y %H:%M')}**\n",
            f"**Score global : {report.overall_score:.1f}/100**\n",
        ]

        if report.failed_checks:
            lines.append(f"❌ **{len(report.failed_checks)} non-conformité(s) :**")
            for check in report.failed_checks:
                lines.append(f"  • {check.details}")
                if check.remediation_actions:
                    for action in check.remediation_actions:
                        lines.append(f"    → {action}")

        if report.warning_checks:
            lines.append(f"\n⚠️ **{len(report.warning_checks)} avertissement(s) :**")
            for check in report.warning_checks:
                lines.append(f"  • {check.details}")

        if report.passed_checks:
            lines.append(f"\n✅ **{len(report.passed_checks)} vérification(s) conforme(s)**")

        return "\n".join(lines)
