# Devoirs IA - Agent Pédagogique (Façade)
# Cœur du système : guide l'enfant sans donner la réponse
#
# Architecture modulaire (human-readable-code-extended) :
#   - Domain  : types, enums, interfaces (ports)
#   - Application : use case d'orchestration
#   - Infrastructure : implémentations concrètes (NVIDIA, prompt, analyseur)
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
from app.domain.pedagogical.types import PedagogicalAction
from app.infrastructure.pedagogical import (
    NVIDIAAdapter,
    PedagogicalActionAnalyzer,
    PedagogicalPromptBuilder,
)
from app.infrastructure.pedagogical.session_store import InMemorySessionStore


class PedagogicalAgent:
    """
    Façade de l'agent pédagogique.

    Assemble les ports et le use case pour exposer une API simple :
    `process_message(message, session_id, child_id, subject, conversation_history)`
    """

    def __init__(
        self,
        llm_port: Optional[PedagogicalLLMPort] = None,
        prompt_port: Optional[PedagogicalPromptPort] = None,
        analyzer_port: Optional[PedagogicalActionAnalyzerPort] = None,
        session_store: Optional[PedagogicalSessionStorePort] = None,
    ) -> None:
        self._use_case = ProcessChildMessageUseCase(
            llm_port=llm_port or NVIDIAAdapter(),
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
        """
        # Récupérer le contexte de session
        context = self._use_case._session_store.get_context(
            session_id=session_id,
            child_id=child_id,
            subject=subject,
        )

        # Construire les messages (même logique que dans le use case)
        system_prompt = self._use_case._prompt.build_system_prompt()
        fading_instruction = self._use_case._fading_instruction(context.fading_level)
        system_prompt_with_fading = f"{system_prompt}\n\n{fading_instruction}"

        messages: list[dict] = [
            {"role": "system", "content": system_prompt_with_fading}
        ]

        # Few-shot examples
        for example in self._use_case._prompt.build_few_shot_examples():
            messages.append({"role": "user", "content": example["user"]})
            messages.append({"role": "assistant", "content": example["assistant"]})

        # Historique conversation
        max_history = 20
        for msg in context.conversation_history[-max_history:]:
            messages.append(msg)

        # Message actuel de l'enfant
        messages.append({"role": "user", "content": message})

        return messages


# Instance globale (injection par défaut avec toutes les implémentations concrètes)
pedagogical_agent = PedagogicalAgent()
