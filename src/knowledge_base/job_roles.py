"""
PharmaHR Agent — Base de connaissances : Fiches de Poste Pharmacie.

Définit les rôles, responsabilités, compétences requises et conditions
d'exercice pour chaque poste en pharmacie d'officine.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class JobRole:
    """Description d'un poste en pharmacie."""

    code: str
    title: str
    title_fr: str
    description: str
    responsibilities: list[str]
    required_diplomas: list[str]
    required_certifications: list[str]
    can_handle_controlled_substances: bool
    can_dispense_medications: bool
    can_supervise: bool
    min_education_years: int
    salary_range_annual: tuple[int, int]  # (min, max) en euros brut


PHARMACY_JOB_ROLES: dict[str, JobRole] = {
    "pharmacien_titulaire": JobRole(
        code="pharmacien_titulaire",
        title="Pharmacy Owner / Head Pharmacist",
        title_fr="Pharmacien Titulaire",
        description=(
            "Le pharmacien titulaire est le responsable légal de l'officine. "
            "Il est garant de la qualité et de la sécurité de la dispensation "
            "des médicaments, de la gestion de l'équipe et de la conformité "
            "réglementaire de l'établissement."
        ),
        responsibilities=[
            "Responsabilité légale de l'officine",
            "Dispensation et conseil pharmaceutique",
            "Supervision de l'ensemble du personnel",
            "Gestion des stupéfiants et substances contrôlées",
            "Validation des ordonnances",
            "Relations avec l'ARS et l'Ordre des pharmaciens",
            "Gestion financière et administrative",
            "Formation et encadrement des stagiaires",
            "Pharmacovigilance et déclarations",
        ],
        required_diplomas=["Diplôme d'État de Docteur en Pharmacie"],
        required_certifications=["Inscription Ordre des Pharmaciens (Section A)"],
        can_handle_controlled_substances=True,
        can_dispense_medications=True,
        can_supervise=True,
        min_education_years=6,
        salary_range_annual=(45000, 80000),
    ),
    "pharmacien_adjoint": JobRole(
        code="pharmacien_adjoint",
        title="Assistant Pharmacist",
        title_fr="Pharmacien Adjoint",
        description=(
            "Le pharmacien adjoint assiste le titulaire dans toutes les activités "
            "pharmaceutiques. Il peut le remplacer en son absence et dispose des "
            "mêmes compétences de dispensation."
        ),
        responsibilities=[
            "Dispensation des médicaments sur ordonnance",
            "Conseil pharmaceutique aux patients",
            "Préparations magistrales et officinales",
            "Gestion des stupéfiants (sous responsabilité du titulaire)",
            "Encadrement des préparateurs et étudiants",
            "Participation aux gardes et astreintes",
            "Suivi des patients chroniques",
            "Vaccination (si habilité)",
        ],
        required_diplomas=["Diplôme d'État de Docteur en Pharmacie"],
        required_certifications=["Inscription Ordre des Pharmaciens (Section A ou D)"],
        can_handle_controlled_substances=True,
        can_dispense_medications=True,
        can_supervise=True,
        min_education_years=6,
        salary_range_annual=(35000, 55000),
    ),
    "préparateur": JobRole(
        code="préparateur",
        title="Pharmacy Technician",
        title_fr="Préparateur en Pharmacie",
        description=(
            "Le préparateur en pharmacie seconde le pharmacien dans ses fonctions "
            "quotidiennes. Il délivre les médicaments sur ordonnance sous le contrôle "
            "du pharmacien et réalise les préparations magistrales."
        ),
        responsibilities=[
            "Délivrance des médicaments sous contrôle du pharmacien",
            "Préparations magistrales et officinales",
            "Accueil et conseil de premier niveau",
            "Gestion des stocks et commandes",
            "Réception et rangement des commandes",
            "Vérification des péremptions",
            "Tiers-payant et facturation",
            "Participation à l'inventaire",
        ],
        required_diplomas=[
            "BP Préparateur en Pharmacie",
            "ou DEUST Préparateur Technicien en Pharmacie (PTP)",
        ],
        required_certifications=[],
        can_handle_controlled_substances=True,
        can_dispense_medications=True,
        can_supervise=False,
        min_education_years=2,
        salary_range_annual=(22000, 32000),
    ),
    "étudiant": JobRole(
        code="étudiant",
        title="Pharmacy Student",
        title_fr="Étudiant en Pharmacie",
        description=(
            "L'étudiant en pharmacie effectue un stage officinal obligatoire "
            "ou travaille à temps partiel. Il agit sous la supervision directe "
            "d'un pharmacien et ne peut exercer certains actes de manière autonome."
        ),
        responsibilities=[
            "Accueil des patients (sous supervision)",
            "Aide à la délivrance (sous contrôle pharmacien)",
            "Rangement et gestion des stocks",
            "Préparations simples (sous supervision)",
            "Observation et apprentissage",
        ],
        required_diplomas=[
            "Inscription en études de pharmacie (3ème année minimum)",
        ],
        required_certifications=[],
        can_handle_controlled_substances=False,
        can_dispense_medications=False,
        can_supervise=False,
        min_education_years=3,
        salary_range_annual=(12000, 18000),
    ),
    "rayonniste": JobRole(
        code="rayonniste",
        title="Pharmacy Shelf Stocker / Sales Associate",
        title_fr="Rayonniste",
        description=(
            "Le rayonniste assure la mise en rayon des produits de parapharmacie, "
            "l'étiquetage, le conseil en produits non médicamenteux et le maintien "
            "de l'espace de vente."
        ),
        responsibilities=[
            "Mise en rayon des produits de parapharmacie",
            "Conseil en cosmétique, diététique, hygiène",
            "Étiquetage et veille sur les prix",
            "Entretien de l'espace de vente",
            "Gestion des vitrines et PLV",
            "Inventaire des produits hors médicaments",
        ],
        required_diplomas=[],
        required_certifications=[],
        can_handle_controlled_substances=False,
        can_dispense_medications=False,
        can_supervise=False,
        min_education_years=0,
        salary_range_annual=(20000, 26000),
    ),
}


def get_job_role(role_code: str) -> JobRole | None:
    """Retourne la fiche de poste par code de rôle."""
    return PHARMACY_JOB_ROLES.get(role_code)


def get_all_job_roles() -> list[JobRole]:
    """Retourne toutes les fiches de poste."""
    return list(PHARMACY_JOB_ROLES.values())


def format_job_roles_for_prompt() -> str:
    """Formate les fiches de poste pour inclusion dans un prompt LLM."""
    lines = ["=== FICHES DE POSTE — PHARMACIE D'OFFICINE ===\n"]
    for role in PHARMACY_JOB_ROLES.values():
        lines.append(f"### {role.title_fr} ({role.code})")
        lines.append(f"  {role.description}")
        lines.append(f"  Diplômes requis: {', '.join(role.required_diplomas) or 'Aucun'}")
        lines.append(
            f"  Substances contrôlées: {'Oui' if role.can_handle_controlled_substances else 'Non'}"
        )
        lines.append(
            f"  Dispensation: {'Oui' if role.can_dispense_medications else 'Non'}"
        )
        lines.append("")
    return "\n".join(lines)
