# Devoirs IA - Domaine Pédagogique - Interfaces (Ports)

from typing import List, Optional

from .types import ChildMessage, PedagogicalAction, PedagogicalContext, PedagogicalResponse


class PedagogicalPromptPort:
    """Port pour construire le prompt système pédagogique."""

    def build_system_prompt(self) -> str:
        """Construit le prompt système de l'IA pédagogique."""
        ...

    def build_few_shot_examples(self) -> List[dict]:
        """Construit les exemples few-shot pour guider le comportement de l'IA."""
        ...


class PedagogicalActionAnalyzerPort:
    """Port pour analyser l'action pédagogique dans une réponse LLM."""

    def analyze(
        self, response_text: str, user_message: str
    ) -> tuple[PedagogicalAction, Optional[bool]]:
        """
        Analyse une réponse LLM pour en extraire l'action pédagogique.

        Returns:
            Tuple: (action, is_correct)
        """
        ...


class PedagogicalSessionStorePort:
    """Port pour accéder au contexte d'une session pédagogique (historique, fading)."""

    def get_context(self, session_id: str, child_id: str, subject: str) -> PedagogicalContext:
        """Récupère le contexte d'une session existante."""
        ...

    def save_context(self, context: PedagogicalContext) -> None:
        """Sauvegarde le contexte d'une session."""
        ...


class PedagogicalLLMPort:
    """Port pour appeler le LLM (NVIDIA NIM ou autre)."""

    async def chat_completion(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: int = 500,
        stream: bool = False,
    ) -> dict:
        """
        Appel chat completion au LLM.

        Returns:
            Dict avec au moins une clé "content" contenant la réponse texte.
        """
        ...
