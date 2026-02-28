"""
PharmaHR Agent — Validateurs Utilitaires.

Fonctions de validation pour les entrées utilisateur et les données métier.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Optional


def validate_date_range(
    start_date: date,
    end_date: date,
    max_days: int = 365,
) -> tuple[bool, str]:
    """
    Valide une plage de dates.

    Args:
        start_date: Date de début.
        end_date: Date de fin.
        max_days: Durée maximale en jours.

    Returns:
        Tuple (valid, message).
    """
    if end_date < start_date:
        return False, "La date de fin doit être postérieure à la date de début."
    if (end_date - start_date).days > max_days:
        return False, f"La durée ne peut pas excéder {max_days} jours."
    if start_date < date.today() - timedelta(days=1):
        return False, "La date de début ne peut pas être dans le passé."
    return True, "OK"


def validate_employee_id(employee_id: str) -> tuple[bool, str]:
    """
    Valide le format d'un identifiant employé.

    Format attendu : EMP suivi de 3 chiffres (ex: EMP001).
    """
    pattern = r"^EMP\d{3,4}$"
    if re.match(pattern, employee_id):
        return True, "OK"
    return False, f"Format d'identifiant invalide : '{employee_id}'. Format attendu : EMP001."


def validate_email(email: str) -> tuple[bool, str]:
    """Valide une adresse email."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if re.match(pattern, email):
        return True, "OK"
    return False, f"Adresse email invalide : '{email}'."


def validate_phone(phone: str) -> tuple[bool, str]:
    """Valide un numéro de téléphone français."""
    cleaned = re.sub(r"[\s.\-]", "", phone)
    pattern = r"^(\+33|0)[1-9]\d{8}$"
    if re.match(pattern, cleaned):
        return True, "OK"
    return False, f"Numéro de téléphone invalide : '{phone}'. Format attendu : 06 12 34 56 78."


def validate_hours(hours: float, min_h: float = 0, max_h: float = 24) -> tuple[bool, str]:
    """Valide un nombre d'heures."""
    if hours < min_h:
        return False, f"Les heures ({hours}h) ne peuvent pas être inférieures à {min_h}h."
    if hours > max_h:
        return False, f"Les heures ({hours}h) ne peuvent pas dépasser {max_h}h."
    return True, "OK"


def parse_date_fr(date_str: str) -> Optional[date]:
    """
    Parse une date en format français (JJ/MM/AAAA ou JJ-MM-AAAA).

    Args:
        date_str: Date en chaîne de caractères.

    Returns:
        Objet date ou None si invalide.
    """
    formats = ["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def sanitize_input(text: str, max_length: int = 1000) -> str:
    """
    Nettoie et tronque une entrée utilisateur.

    Args:
        text: Texte brut.
        max_length: Longueur maximale.

    Returns:
        Texte nettoyé.
    """
    cleaned = text.strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length] + "..."
    return cleaned


def format_currency(amount: float) -> str:
    """Formate un montant en euros."""
    return f"{amount:,.2f} €".replace(",", " ").replace(".", ",")


def calculate_working_days(start_date: date, end_date: date) -> int:
    """
    Calcule le nombre de jours ouvrés entre deux dates.

    Exclut les samedis et dimanches (pas les jours fériés).
    """
    if end_date < start_date:
        return 0
    total = 0
    current = start_date
    while current <= end_date:
        if current.weekday() < 5:  # Lundi à Vendredi
            total += 1
        current += timedelta(days=1)
    return total
