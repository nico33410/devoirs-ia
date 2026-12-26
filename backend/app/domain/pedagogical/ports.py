# Devoirs IA - Domaine Pédagogique - Interfaces (Ports)

from typing import AsyncIterator, List, Optional

from .types import PedagogicalAction, PedagogicalContext


class PedagogicalPromptPort:
    """Port pour construire le prompt système pédagogique."""

    def build_system_prompt(self) -> str:
        """Construit le prompt système de l'IA pédagogique."""
        raise NotImplementedError

    def build_few_shot_examples(self) -> List[dict]:
        """Construit les exemples few-shot pour guider le comportement de l'IA."""
        raise NotImplementedError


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
        raise NotImplementedError


class PedagogicalSessionStorePort:
    """Port pour accéder au contexte d'une session pédagogique (historique, fading)."""

    def get_context(
        self, session_id: str, child_id: str, subject: str
    ) -> PedagogicalContext:
        """Récupère le contexte d'une session existante."""
        raise NotImplementedError

    def save_context(self, context: PedagogicalContext) -> None:
        """Sauvegarde le contexte d'une session."""
        raise NotImplementedError


class PedagogicalLLMPort:
    """
    Port pour appeler le LLM (tout fournisseur compatible OpenAI).

    Deux méthodes séparées (Interface Segregation) : réponse complète
    ou streaming — le type de retour n'est pas le même.
    """

    async def chat_completion(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: int = 500,
    ) -> dict:
        """
        Appel chat completion complet au LLM.

        Returns:
            Dict avec au moins une clé "content" contenant la réponse texte.
        """
        raise NotImplementedError

    def stream_completion(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: int = 500,
    ) -> AsyncIterator[dict]:
        """
        Appel chat completion en streaming au LLM.

        Returns:
            Itérateur async de chunks {"content": str, "finish_reason": ...}.
        """
        raise NotImplementedError
