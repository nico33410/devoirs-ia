# Devoirs IA - OCR Tasks
# Tâches asynchrones pour traitement images (devoirs photos)

import hashlib
import subprocess
from pathlib import Path
from typing import Any, Dict

import structlog
from celery import shared_task

from app.config import settings

logger = structlog.get_logger()


def _validate_file_path(file_path: str) -> Path:
    """
    Valide et normalise le chemin de fichier pour prévenir la traversée de répertoires.

    Args:
        file_path: Chemin relatif vers le fichier

    Returns:
        Path absolu validé dans le dossier uploads

    Raises:
        ValueError: Si le chemin tente de sortir du dossier uploads
    """
    # Construire le chemin complet
    full_path = (settings.DATA_DIR / "uploads" / file_path).resolve()
    uploads_dir = (settings.DATA_DIR / "uploads").resolve()

    # Vérifier que le chemin résolu est bien dans le dossier uploads
    if not full_path.is_relative_to(uploads_dir):
        logger.error(
            "ocr_path_traversal_attempt", file_path=file_path, resolved=str(full_path)
        )
        raise ValueError(
            "Chemin invalide: tentative de traversée de répertoire détectée"
        )

    return full_path


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_image_ocr(
    self, file_path: str, session_id: str, child_id: str
) -> Dict[str, Any]:
    """
    Traite une image : OCR + extraction texte structuré

    Args:
        file_path: Chemin relatif vers le fichier uploadé
        session_id: ID de la session
        child_id: ID de l'enfant

    Returns:
        Dict avec texte extrait, confidence, métadonnées
    """
    # Valider le chemin (protection contre path traversal)
    try:
        full_path = _validate_file_path(file_path)
    except ValueError as e:
        logger.error("ocr_path_traversal_blocked", file_path=file_path, error=str(e))
        return {"error": "Chemin invalide", "text": ""}

    if not full_path.exists():
        logger.error("ocr_file_not_found", path=str(full_path))
        return {"error": "File not found", "text": ""}

    try:
        # Hash du fichier — future clé de cache Redis : f"ocr:{file_hash}"
        file_hash = _calculate_hash(full_path)

        # TODO: Vérifier cache Redis

        # Exécuter Tesseract
        result = _run_tesseract(full_path)

        # Post-traitement
        cleaned_text = _clean_ocr_text(result["text"])

        # TODO: Sauvegarder en cache

        logger.info(
            "ocr_completed",
            session_id=session_id,
            child_id=child_id,
            text_length=len(cleaned_text),
            confidence=result["confidence"],
        )

        return {
            "text": cleaned_text,
            "confidence": result["confidence"],
            "language": settings.OCR_LANGUAGE,
            "file_hash": file_hash,
        }

    except Exception as e:
        logger.exception("ocr_failed", path=str(full_path), error=str(e))
        raise self.retry(exc=e)


def _calculate_hash(file_path: Path) -> str:
    """Calcule SHA256 du fichier"""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _run_tesseract(image_path: Path) -> Dict[str, Any]:
    """Exécute Tesseract OCR sur une image"""
    cmd = [
        "tesseract",
        str(image_path),
        "stdout",
        "-l",
        settings.OCR_LANGUAGE,
        "--psm",
        "6",  # Assume a single uniform block of text
        "--dpi",
        str(settings.OCR_DPI),
        "-c",
        "preserve_interword_spaces=1",
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
    )

    if result.returncode != 0:
        raise RuntimeError(f"Tesseract failed: {result.stderr}")

    # Tesseract ne donne pas de confidence facilement sans hOCR
    # Pour MVP: confidence par défaut, améliorer plus tard
    return {
        "text": result.stdout.strip(),
        "confidence": 0.85,  # Placeholder
    }


def _clean_ocr_text(text: str) -> str:
    """Nettoie le texte OCR (supprime artefacts, normalise)"""
    import re

    # Supprimer lignes vides multiples
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Corriger artefacts courants
    replacements = {
        "ﬁ": "fi",
        "ﬂ": "fl",
        "—": "-",
        "–": "-",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    return text.strip()


@shared_task(bind=True)
def process_pdf_ocr(
    self, file_path: str, session_id: str, child_id: str
) -> Dict[str, Any]:
    """Traite un PDF : conversion en images + OCR chaque page"""
    # Valider le chemin (la variable sera utilisée par l'implémentation pdf2image)
    try:
        _validate_file_path(file_path)
    except ValueError as e:
        logger.error(
            "pdf_ocr_path_traversal_blocked", file_path=file_path, error=str(e)
        )
        return {"error": "Chemin invalide", "text": ""}

    # TODO: Implémenter avec pdf2image + OCR par page
    logger.warning("pdf_ocr_not_implemented", path=file_path)
    return {"error": "PDF OCR not implemented yet", "text": ""}
