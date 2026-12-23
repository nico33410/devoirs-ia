# Devoirs IA - Infrastructure Pédagogique - Session Store (mémoire)

from typing import Optional

from app.domain.pedagogical.ports import PedagogicalSessionStorePort
from app.domain.pedagogical.types import PedagogicalContext


class InMemorySessionStore(PedagogicalSessionStorePort):
    """
    Implémentation en mémoire du Port PedagogicalSessionStorePort.

    Stocke les contextes de session dans un dictionnaire Python.
    Adapté pour le MVP (mon instance, pas de concurrence multi-processus).
    """

    def __init__(self) -> None:
        self._stores: dict[str, PedagogicalContext] = {}

    def get_context(
        self, session_id: str, child_id: str, subject: str
    ) -> PedagogicalContext:
        """Récupère le contexte d'une session existante, ou en crée un nouveau."""
        if session_id in self._stores:
            return self._stores[session_id]

        return PedagogicalContext(
            session_id=session_id,
            child_id=child_id,
            subject=subject,
            conversation_history=[],
            fading_level=0,
        )

    def save_context(self, context: PedagogicalContext) -> None:
        """Sauvegarde le contexte d'une session."""
        self._stores[context.session_id] = context
