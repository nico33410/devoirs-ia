# Devoirs IA - Application Pédagogique - Use Case

from dataclasses import dataclass
from typing import Optional

from app.domain.pedagogical.ports import (
    PedagogicalLLMPort,
    PedagogicalPromptPort,
    PedagogicalSessionStorePort,
    PedagogicalActionAnalyzerPort,
)
from app.domain.pedagogical.types import (
    ChildMessage,
    PedagogicalContext,
    PedagogicalResponse,
    PedagogicalAction,
)


@dataclass
class ProcessChildMessageRequest:
    """Requête d'entrée du cas d'usage 'Traiter message enfant'."""

    content: str
    session_id: str
    child_id: str
    subject: str


@dataclass
class ProcessChildMessageResponse:
    """Réponse du cas d'usage 'Traiter message enfant'."""

    response_text: str
    action: PedagogicalAction
    is_correct: Optional[bool]


class ProcessChildMessageUseCase:
    """
    Cas d'usage : Traiter un message enfant et générer une réponse pédagogique.

    Responsabilités :
    1. Récupérer/conserver le contexte de session (historique, fading level)
    2. Construire le prompt pour le LLM (system + few-shot + historique + message)
    3. Appeler le LLM
    4. Analyser l'action pédagogique dans la réponse
    5. Mettre à jour le contexte (fading, historique)
    6. Retourner la réponse pédagogique structurée
    """

    def __init__(
        self,
        llm_port: PedagogicalLLMPort,
        prompt_port: PedagogicalPromptPort,
        analyzer_port: PedagogicalActionAnalyzerPort,
        session_store: PedagogicalSessionStorePort,
    ) -> None:
        self._llm = llm_port
        self._prompt = prompt_port
        self._analyzer = analyzer_port
        self._session_store = session_store

    async def execute(self, request: ProcessChildMessageRequest) -> ProcessChildMessageResponse:
        """Exécute le cas d'usage complet."""
        # 1. Récupérer ou créer le contexte de session
        context = self._session_store.get_context(
            session_id=request.session_id,
            child_id=request.child_id,
            subject=request.subject,
        )

        # 2. Construire les messages pour le LLM (inclut le niveau de fading)
        messages = self._build_messages(context, request.content)

        # 3. Appeler le LLM
        llm_result = await self._llm.chat_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=500,
        )
        response_text = llm_result["content"].strip()

        # 4. Analyser l'action pédagogique
        action, is_correct = self._analyzer.analyze(response_text, request.content)

        # 5. Mettre à jour le contexte (historique + fading)
        self._update_context(context, request.content, response_text, action, is_correct)
        self._session_store.save_context(context)

        # 6. Construire et retourner la réponse
        pedagogical_response = PedagogicalResponse(
            content=response_text,
            action=action,
            is_correct=is_correct,
        )

        return ProcessChildMessageResponse(
            response_text=pedagogical_response.content,
            action=pedagogical_response.action,
            is_correct=pedagogical_response.is_correct,
        )

    def _build_messages(
        self, context: PedagogicalContext, child_message: str
    ) -> list[dict]:
        """Construit la liste de messages pour l'appel LLM."""
        # System prompt enrichi avec le niveau de fading actuel
        system_prompt = self._prompt.build_system_prompt()
        fading_instruction = self._fading_instruction(context.fading_level)
        system_prompt_with_fading = f"{system_prompt}\n\n{fading_instruction}"

        messages: list[dict] = [
            {"role": "system", "content": system_prompt_with_fading}
        ]

        # Few-shot examples
        for example in self._prompt.build_few_shot_examples():
            messages.append({"role": "user", "content": example["user"]})
            messages.append({"role": "assistant", "content": example["assistant"]})

        # Historique conversation (limité pour éviter le contexte trop long)
        max_history = 20  # 10 tours max
        for msg in context.conversation_history[-max_history:]:
            messages.append(msg)

        # Message actuel de l'enfant
        messages.append({"role": "user", "content": child_message})

        return messages

    @staticmethod
    def _fading_instruction(fading_level: int) -> str:
        """Retourne l'instruction de fading à ajouter au system prompt selon le niveau."""
        if fading_level <= 1:
            return (
                "NIVEAU DE GUIDAGE : MAXIMAL. L'enfant débute ou bloque. "
                "Sois très guidant : pose des questions précises, donne des indices clairs, "
                "décompose en petites étapes."
            )
        if fading_level <= 3:
            return (
                "NIVEAU DE GUIDAGE : MODÉRÉ. L'enfant progresse. "
                "Pose des questions ouvertes, donne des indices partiels, laisse l'enfant réfléchir."
            )
        return (
            "NIVEAU DE GUIDAGE : FAIBLE. L'enfant maîtrise. "
            "Pose peu de questions, laisse l'enfant expliquer seul, "
            "encourage l'autonomie et la récitation."
        )

    def _update_context(
        self,
        context: PedagogicalContext,
        user_message: str,
        assistant_response: str,
        action: PedagogicalAction,
        is_correct: Optional[bool],
    ) -> None:
        """Met à jour le contexte de session après un tour de conversation."""
        # Ajouter à l'historique
        context.conversation_history.append({"role": "user", "content": user_message})
        context.conversation_history.append(
            {"role": "assistant", "content": assistant_response}
        )

        # Logique fading adaptative
        if action == PedagogicalAction.VALIDATION and is_correct is True:
            # L'enfant a trouvé la bonne réponse : on réduit la guidance
            context.fading_level = min(context.fading_level + 1, 5)
        elif action == PedagogicalAction.ENCOURAGEMENT and is_correct is False:
            # L'enfant a fait une erreur : on maintient ou augmente légèrement la guidance
            context.fading_level = max(context.fading_level, 0)
        elif action in (PedagogicalAction.HINT, PedagogicalAction.QUESTION):
            # L'enfant a eu besoin d'une question ou d'un indice : on maintient
            context.fading_level = max(context.fading_level, 0)
        elif action == PedagogicalAction.RECITATION:
            # L'enfant est en mode récitation : on maintient le niveau actuel
            pass
