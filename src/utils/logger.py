"""
PharmaHR Agent — Logger Utilitaire.

Configure le logging centralisé avec formatage cohérent.
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path


def setup_logger(
    name: str = "pharma_hr",
    level: int = logging.INFO,
    log_to_file: bool = False,
    log_dir: str = "logs",
) -> logging.Logger:
    """
    Configure et retourne un logger avec formatage cohérent.

    Args:
        name: Nom du logger.
        level: Niveau de logging.
        log_to_file: Si True, écrit aussi dans un fichier.
        log_dir: Répertoire des fichiers de log.

    Returns:
        Logger configuré.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(level)

    # Format
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (optionnel)
    if log_to_file:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        filename = log_path / f"pharma_hr_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(filename, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(module_name: str) -> logging.Logger:
    """
    Obtient un logger enfant avec le nom du module.

    Args:
        module_name: Nom du module appelant.

    Returns:
        Logger enfant.
    """
    return logging.getLogger(f"pharma_hr.{module_name}")
