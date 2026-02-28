"""
PharmaHR Agent — Base de connaissances : Réglementations Pharmaceutiques.

Contient les règles réglementaires françaises applicables aux pharmacies d'officine,
utilisées par l'agent de conformité et le moteur de décision.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Regulation:
    """Représentation d'une règle réglementaire."""

    code: str
    title: str
    description: str
    source: str
    severity: str  # critical, warning, info
    category: str


# ============================================================
#  RÉGLEMENTATIONS — CODE DU TRAVAIL
# ============================================================

LABOR_LAW_REGULATIONS: list[Regulation] = [
    Regulation(
        code="L3121-27",
        title="Durée légale hebdomadaire",
        description=(
            "La durée légale du travail effectif des salariés à temps complet "
            "est fixée à 35 heures par semaine."
        ),
        source="Code du travail, Art. L3121-27",
        severity="warning",
        category="durée_travail",
    ),
    Regulation(
        code="L3121-22",
        title="Durée maximale hebdomadaire absolue",
        description=(
            "La durée hebdomadaire de travail ne peut excéder 44 heures "
            "en moyenne sur une période de 12 semaines consécutives. "
            "La durée maximale absolue est de 48 heures sur une semaine isolée."
        ),
        source="Code du travail, Art. L3121-20 à L3121-22",
        severity="critical",
        category="durée_travail",
    ),
    Regulation(
        code="L3121-18",
        title="Durée quotidienne maximale",
        description=(
            "La durée quotidienne de travail effectif par salarié ne peut "
            "excéder 10 heures, sauf dérogations."
        ),
        source="Code du travail, Art. L3121-18",
        severity="critical",
        category="durée_travail",
    ),
    Regulation(
        code="L3131-1",
        title="Repos quotidien",
        description=(
            "Tout salarié bénéficie d'un repos quotidien d'une durée minimale "
            "de 11 heures consécutives entre deux journées de travail."
        ),
        source="Code du travail, Art. L3131-1",
        severity="critical",
        category="repos",
    ),
    Regulation(
        code="L3132-2",
        title="Repos hebdomadaire",
        description=(
            "Le repos hebdomadaire a une durée minimale de 24 heures consécutives "
            "auxquelles s'ajoutent les 11 heures de repos quotidien, soit 35 heures."
        ),
        source="Code du travail, Art. L3132-2",
        severity="critical",
        category="repos",
    ),
    Regulation(
        code="L3121-16",
        title="Temps de pause",
        description=(
            "Dès que le temps de travail quotidien atteint 6 heures, "
            "le salarié bénéficie d'un temps de pause d'une durée minimale "
            "de 20 minutes consécutives."
        ),
        source="Code du travail, Art. L3121-16",
        severity="warning",
        category="pause",
    ),
    Regulation(
        code="L3141-1",
        title="Congés payés annuels",
        description=(
            "Tout salarié a droit chaque année à un congé payé à la charge "
            "de l'employeur. Le salarié acquiert 2,5 jours ouvrables par mois "
            "de travail effectif, soit 30 jours ouvrables (5 semaines) par an."
        ),
        source="Code du travail, Art. L3141-1 à L3141-3",
        severity="info",
        category="congés",
    ),
]


# ============================================================
#  RÉGLEMENTATIONS — CODE DE LA SANTÉ PUBLIQUE (Pharmacie)
# ============================================================

PHARMACY_REGULATIONS: list[Regulation] = [
    Regulation(
        code="L5125-20",
        title="Présence obligatoire du pharmacien",
        description=(
            "Une officine de pharmacie doit être placée sous la responsabilité "
            "et le contrôle effectif d'un pharmacien. La présence d'au moins un "
            "pharmacien (titulaire ou adjoint) est obligatoire pendant toutes "
            "les heures d'ouverture au public."
        ),
        source="Code de la santé publique, Art. L5125-20",
        severity="critical",
        category="présence_pharmacien",
    ),
    Regulation(
        code="R5125-37",
        title="Présence du titulaire",
        description=(
            "Le pharmacien titulaire d'officine doit exercer personnellement "
            "sa profession. Il ne peut se faire remplacer que dans les "
            "conditions prévues aux articles R. 5125-39 à R. 5125-45."
        ),
        source="Code de la santé publique, Art. R5125-37",
        severity="warning",
        category="présence_pharmacien",
    ),
    Regulation(
        code="L4221-1",
        title="Conditions d'exercice de la pharmacie",
        description=(
            "Nul ne peut exercer la profession de pharmacien s'il n'est "
            "titulaire du diplôme français d'État de docteur en pharmacie "
            "ou de pharmacien et inscrit au tableau de l'Ordre des pharmaciens."
        ),
        source="Code de la santé publique, Art. L4221-1",
        severity="critical",
        category="qualifications",
    ),
    Regulation(
        code="L4241-1",
        title="Préparateurs en pharmacie",
        description=(
            "Les préparateurs en pharmacie sont seuls autorisés à seconder "
            "le titulaire de l'officine et les pharmaciens qui l'assistent. "
            "Ils doivent être titulaires du brevet professionnel de préparateur "
            "en pharmacie ou du DEUST."
        ),
        source="Code de la santé publique, Art. L4241-1",
        severity="critical",
        category="qualifications",
    ),
    Regulation(
        code="R4021-1",
        title="Développement Professionnel Continu (DPC)",
        description=(
            "Chaque professionnel de santé doit justifier, sur une période "
            "de trois ans, de son engagement dans une démarche de DPC comportant "
            "au moins deux types d'actions parmi : formation continue, "
            "évaluation des pratiques professionnelles, gestion des risques."
        ),
        source="Code de la santé publique, Art. R4021-1 et suivants",
        severity="warning",
        category="formation",
    ),
    Regulation(
        code="R5132-1",
        title="Substances vénéneuses",
        description=(
            "Les substances classées comme vénéneuses (stupéfiants, psychotropes) "
            "ne peuvent être détenues, préparées et dispensées que par des "
            "pharmaciens ou sous leur contrôle direct par des préparateurs "
            "en pharmacie qualifiés."
        ),
        source="Code de la santé publique, Art. R5132-1",
        severity="critical",
        category="substances_contrôlées",
    ),
    Regulation(
        code="R5132-35",
        title="Registre des stupéfiants",
        description=(
            "Le pharmacien doit tenir un registre spécial des stupéfiants "
            "coté et paraphé par le maire ou le commissaire de police. "
            "Ce registre doit être conservé 10 ans."
        ),
        source="Code de la santé publique, Art. R5132-35",
        severity="critical",
        category="substances_contrôlées",
    ),
]


# ============================================================
#  CONSTANTES OPÉRATIONNELLES
# ============================================================

MAX_WEEKLY_HOURS_LEGAL = 35
MAX_WEEKLY_HOURS_ABSOLUTE = 48
MAX_WEEKLY_HOURS_AVERAGE_12W = 44
MAX_DAILY_HOURS = 10
MIN_DAILY_REST_HOURS = 11
MIN_WEEKLY_REST_HOURS = 35  # 24 + 11
MIN_BREAK_AFTER_6H_MINUTES = 20
MIN_PHARMACISTS_PRESENT = 1
ANNUAL_LEAVE_DAYS = 25  # Jours ouvrés
DPC_CYCLE_YEARS = 3


def get_all_regulations() -> list[Regulation]:
    """Retourne toutes les réglementations."""
    return LABOR_LAW_REGULATIONS + PHARMACY_REGULATIONS


def get_regulations_by_category(category: str) -> list[Regulation]:
    """Retourne les réglementations d'une catégorie donnée."""
    return [r for r in get_all_regulations() if r.category == category]


def get_critical_regulations() -> list[Regulation]:
    """Retourne les réglementations critiques."""
    return [r for r in get_all_regulations() if r.severity == "critical"]


def format_regulations_for_prompt() -> str:
    """Formate toutes les réglementations pour inclusion dans un prompt LLM."""
    lines = ["=== RÉGLEMENTATIONS APPLICABLES ===\n"]
    for reg in get_all_regulations():
        lines.append(
            f"[{reg.severity.upper()}] {reg.code} — {reg.title}\n"
            f"  {reg.description}\n"
            f"  Source: {reg.source}\n"
        )
    return "\n".join(lines)
