# Devoirs IA - Agent Pédagogique (Façade)
# Cœur du système : guide l'enfant sans donner la réponse
#
# Architecture modulaire (human-readable-code-extended) :
#   - Domain  : types, enums, interfaces (ports)
#   - Application : use case d'orchestration
#   - Infrastructure : implémentations concrètes (LLM compatible OpenAI, prompt, analyseur)
#   - Présentation : cette façade qui assemble et expose l'API publique

from typing import List, Optional, Tuple

from app.application.pedagogical import (
    ProcessChildMessageRequest,
    ProcessChildMessageUseCase,
)
from app.domain.pedagogical.ports import (
    PedagogicalActionAnalyzerPort,
    PedagogicalLLMPort,
    PedagogicalPromptPort,
    PedagogicalSessionStorePort,
)
from app.infrastructure.pedagogical import (
    OpenAICompatibleAdapter,
    PedagogicalActionAnalyzer,
    PedagogicalPromptBuilder,
)
from app.infrastructure.pedagogical.session_store import InMemorySessionStore


class PedagogicalAgent:
    """
    Façade de l'agent pédagogique.

    Assemble les ports et le use case pour exposer une API simple :
    - `process_message(...)` : réponse complète (mode non streaming)
    - `build_messages(...)` + `finalize_stream(...)` : mode streaming SSE

    NB : le store de session est par instance d'agent — partager une
    instance unique (singleton) pour que l'historique survive entre
    les requêtes.
    """

    def __init__(
        self,
        llm_port: Optional[PedagogicalLLMPort] = None,
        prompt_port: Optional[PedagogicalPromptPort] = None,
        analyzer_port: Optional[PedagogicalActionAnalyzerPort] = None,
        session_store: Optional[PedagogicalSessionStorePort] = None,
    ) -> None:
        self._use_case = ProcessChildMessageUseCase(
            llm_port=llm_port or OpenAICompatibleAdapter(),
            prompt_port=prompt_port or PedagogicalPromptBuilder(),
            analyzer_port=analyzer_port or PedagogicalActionAnalyzer(),
            session_store=session_store or InMemorySessionStore(),
        )

    async def process_message(
        self,
        message: str,
        session_id: str,
        child_id: str,
        subject: str,
        conversation_history: Optional[List[dict]] = None,
    ) -> Tuple[str, str, Optional[bool]]:
        """
        Traite un message enfant et retourne la réponse pédagogique.

        Returns:
            Tuple: (response_text, action_string, is_correct)
                - action_string: valeur de l'enum PedagogicalAction (ex: "question", "hint")
        """
        request = ProcessChildMessageRequest(
            content=message,
            session_id=session_id,
            child_id=child_id,
            subject=subject,
        )

        response = await self._use_case.execute(request)

        return (
            response.response_text,
            response.action.value,
            response.is_correct,
        )

    def build_messages(
        self,
        message: str,
        session_id: str,
        child_id: str,
        subject: str,
    ) -> list[dict]:
        """
        Construit les messages pour l'appel LLM sans les envoyer.

        Utile pour le streaming SSE où on veut contrôler le générateur.
        Délégué au use case (aucun accès aux internals).
        """
        request = ProcessChildMessageRequest(
            content=message,
            session_id=session_id,
            child_id=child_id,
            subject=subject,
        )
        messages, _context = self._use_case.prepare(request)
        return messages

    def finalize_stream(
        self,
        message: str,
        session_id: str,
        child_id: str,
        subject: str,
        full_response: str,
    ) -> Tuple[str, Optional[bool]]:
        """
        Analyse la réponse entièrement streamée et sauvegarde le contexte
        de session (historique + fading) — équivalent des étapes 3-4 du
        mode non streaming.

        Returns:
            Tuple: (action_string, is_correct)
        """
        action, is_correct = self._use_case.commit_session(
            session_id=session_id,
            child_id=child_id,
            subject=subject,
            user_message=message,
            assistant_response=full_response,
        )
        return action.value, is_correct


# Instance globale (injection par défaut avec toutes les implémentations concrètes).
# NB : ne pas utiliser à la place d'une instance partagée dans les endpoints —
# voir get_pedagogical_agent() dans app/api/v1/interactions.py.
pedagogical_agent = PedagogicalAgent()
