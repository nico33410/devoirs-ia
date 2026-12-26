# Devoirs IA - STT Tasks
# Tâches asynchrones pour Speech-to-Text (Whisper.cpp)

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
            "stt_path_traversal_attempt", file_path=file_path, resolved=str(full_path)
        )
        raise ValueError(
            "Chemin invalide: tentative de traversée de répertoire détectée"
        )

    return full_path


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_audio_stt(
    self, file_path: str, session_id: str, child_id: str, language: str = "fr"
) -> Dict[str, Any]:
    """
    Traite un fichier audio : Speech-to-Text via Whisper.cpp

    Args:
        file_path: Chemin relatif vers le fichier audio
        session_id: ID de la session
        child_id: ID de l'enfant
        language: Code langue (fr, en, etc.)

    Returns:
        Dict avec texte transcrit, confidence, métadonnées
    """
    # Valider le chemin (protection contre path traversal)
    try:
        full_path = _validate_file_path(file_path)
    except ValueError as e:
        logger.error("stt_path_traversal_blocked", file_path=file_path, error=str(e))
        return {"error": "Chemin invalide", "text": ""}

    if not full_path.exists():
        logger.error("stt_file_not_found", path=str(full_path))
        return {"error": "File not found", "text": ""}

    try:
        # Calculer hash pour cache
        file_hash = _calculate_hash(full_path)

        # Convertir en WAV si nécessaire (Whisper.cpp préfère WAV)
        wav_path = _ensure_wav(full_path)

        # Exécuter Whisper.cpp
        result = _run_whisper(wav_path, language)

        # Nettoyer fichier temporaire WAV si créé
        if wav_path != full_path and wav_path.exists():
            wav_path.unlink()

        logger.info(
            "stt_completed",
            session_id=session_id,
            child_id=child_id,
            text_length=len(result["text"]),
            confidence=result["confidence"],
            duration=result.get("duration"),
        )

        return {
            "text": result["text"],
            "confidence": result["confidence"],
            "language": language,
            "duration": result.get("duration"),
            "file_hash": file_hash,
        }

    except Exception as e:
        logger.exception("stt_failed", path=str(full_path), error=str(e))
        raise self.retry(exc=e)


def _calculate_hash(file_path: Path) -> str:
    """Calcule SHA256 du fichier"""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _ensure_wav(audio_path: Path) -> Path:
    """Convertit en WAV 16kHz mono si nécessaire"""
    suffix = audio_path.suffix.lower()
    if suffix == ".wav":
        # Vérifier format (16kHz mono)
        # Pour simplifier: on reconvertit toujours
        pass

    wav_path = audio_path.with_suffix(".wav")

    cmd = [
        "ffmpeg",
        "-y",  # Overwrite
        "-i",
        str(audio_path),
        "-ar",
        "16000",  # Sample rate 16kHz
        "-ac",
        "1",  # Mono
        "-c:a",
        "pcm_s16le",  # PCM 16-bit
        str(wav_path),
    ]

    result = subprocess.run(cmd, capture_output=True, timeout=30)
    if result.returncode != 0:
        logger.warning("ffmpeg_conversion_failed", stderr=result.stderr.decode())
        return audio_path  # Fallback: utiliser original

    return wav_path


def _run_whisper(wav_path: Path, language: str) -> Dict[str, Any]:
    """Exécute Whisper.cpp sur un fichier WAV"""
    model_path = (
        Path(settings.WHISPER_MODELS_DIR) / f"ggml-{settings.WHISPER_MODEL}.bin"
    )

    if not model_path.exists():
        raise FileNotFoundError(f"Whisper model not found: {model_path}")

    cmd = [
        settings.WHISPER_CPP_PATH,
        "-m",
        str(model_path),
        "-f",
        str(wav_path),
        "-l",
        language,
        "-otxt",  # Output text only
        "-np",  # No prints
        "-nt",  # No timestamps
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120,  # Max 2 min pour audio long
    )

    if result.returncode != 0:
        raise RuntimeError(f"Whisper.cpp failed: {result.stderr}")

    # Parser sortie (dernière ligne = texte)
    output_lines = result.stdout.strip().split("\n")
    text = output_lines[-1].strip() if output_lines else ""

    # Whisper.cpp ne donne pas confidence directement
    # Estimation basée sur longueur et langue
    confidence = _estimate_confidence(text, language)

    return {
        "text": text,
        "confidence": confidence,
        "duration": None,  # TODO: parser depuis sortie verbose
    }


def _estimate_confidence(text: str, language: str) -> float:
    """Estime la confidence basée sur heuristiques"""
    if not text:
        return 0.0

    # Facteurs positifs
    score = 0.7

    # Longueur raisonnable
    if 5 < len(text) < 500:
        score += 0.1

    # Mots reconnaissables (pas que caractères spéciaux)
    import re

    words = re.findall(r"\b\w+\b", text.lower())
    if words:
        score += 0.1

    # Pas trop de répétitions (hallucination)
    if len(set(words)) / max(len(words), 1) > 0.5:
        score += 0.1

    return min(score, 0.95)
