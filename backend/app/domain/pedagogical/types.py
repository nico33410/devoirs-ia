# Devoirs IA - Domaine Pédagogique - Types et Value Objects

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class PedagogicalAction(str, Enum):
    """Actions pédagogiques possibles de l'IA."""

    QUESTION = "question"           # Question socratique pour guider la réflexion
    HINT = "hint"                   # Indice partiel, progressif
    VALIDATION = "validation"       # Validation explicite d'une réponse correcte
    RECITATION = "recitation"       # Demande de récitation / reformulation
    ENCOURAGEMENT = "encouragement" # Encouragement après une erreur
    REFORMULATION = "reformulation" # Reformulation positive d'une erreur
    REDIRECT = "redirect"           # Redirection si hors périmètre
    CLARIFICATION = "clarification" # Demande de clarification


@dataclass(frozen=True)
class ChildMessage:
    """Message envoyé par l'enfant."""

    content: str
    session_id: str
    child_id: str
    subject: str


@dataclass(frozen=True)
class PedagogicalResponse:
    """Réponse pédagogique générée par l'IA."""

    content: str
    action: PedagogicalAction
    is_correct: Optional[bool] = None


@dataclass
class PedagogicalContext:
    """Contexte d'une session pédagogique."""

    session_id: str
    child_id: str
    subject: str
    conversation_history: list
    fading_level: int = 0  # 0 = guidance maximale, plus haut = moins d'aide
