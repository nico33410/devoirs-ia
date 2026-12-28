# Devoirs IA - Application Pédagogique - Use Case

from dataclasses import dataclass
from typing import Optional

import structlog

from app.config import settings
from app.domain.pedagogical.ports import (
    PedagogicalActionAnalyzerPort,
    PedagogicalLLMPort,
    PedagogicalPromptPort,
    PedagogicalSessionStorePort,
)
from app.domain.pedagogical.types import PedagogicalAction, PedagogicalContext

logger = structlog.get_logger()

# Réponse de repli quand le LLM ne produit AUCUN contenu (ex. modèle de
# raisonnement ayant épuisé son budget de tokens en réflexion interne —
# bug UAT G-2-2, 2026-12-28). Formulation vérifiée contre les mots-clés de
# l'analyseur : ni « reformule », ni « essaie », ni « répète »… → classée
# QUESTION (elle porte « ? »), ce qui est sémantiquement juste.
EMPTY_RESPONSE_FALLBACK = (
    "Oups ! Je n'ai pas bien compris ta question. "
    "Peux-tu la répéter avec d'autres mots ? 😊"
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

    def prepare(
        self, request: ProcessChildMessageRequest
    ) -> tuple[list[dict], PedagogicalContext]:
        """
        Prépare les messages pour le LLM sans l'appeler (mode streaming).

        Returns:
            Tuple: (messages, contexte_de_session)
        """
        context = self._session_store.get_context(
            session_id=request.session_id,
            child_id=request.child_id,
            subject=request.subject,
        )
        messages = self._build_messages(context, request.content)
        return messages, context

    def commit_session(
        self,
        session_id: str,
        child_id: str,
        subject: str,
        user_message: str,
        assistant_response: str,
    ) -> tuple[PedagogicalAction, Optional[bool]]:
        """
        Analyse une réponse assistant, met à jour et sauvegarde le contexte
        de session (historique + fading).

        Utilisé en mode streaming où la réponse complète n'est disponible
        qu'après la fin du flux SSE.

        Returns:
            Tuple: (action pédagogique, is_correct)
        """
        context = self._session_store.get_context(
            session_id=session_id,
            child_id=child_id,
            subject=subject,
        )
        action, is_correct = self._analyzer.analyze(assistant_response, user_message)
        self._update_context(
            context, user_message, assistant_response, action, is_correct
        )
        self._session_store.save_context(context)
        return action, is_correct

    async def execute(
        self, request: ProcessChildMessageRequest
    ) -> ProcessChildMessageResponse:
        """Exécute le cas d'usage complet (mode non streaming)."""
        # 1. Préparer les messages (contexte de session + fading inclus)
        messages, context = self.prepare(request)

        # 2. Appeler le LLM
        # Budget et température viennent de la config (LLM_MAX_TOKENS /
        # LLM_TEMPERATURE dans .env). Défaut 3000 (validé par expérience A/B,
        # 2026-12-28) : à 500 puis 1500, les modèles de raisonnement épuisaient
        # le budget en réflexion interne et `content` arrivait VIDE
        # (bug UAT G-2-2 — bulle « clarification » vide / « Oups » à tort).
        llm_result = await self._llm.chat_completion(
            messages=messages,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        response_text = (llm_result["content"] or "").strip()
        if not response_text:
            # Filet de sécurité : jamais de bulle vide montrée à l'enfant.
            logger.warning(
                "llm_empty_response",
                session_id=request.session_id,
                subject=request.subject,
            )
            response_text = EMPTY_RESPONSE_FALLBACK

        # 3. Analyser l'action pédagogique
        action, is_correct = self._analyzer.analyze(response_text, request.content)

        # 4. Mettre à jour le contexte (historique + fading) et sauvegarder
        self._update_context(
            context, request.content, response_text, action, is_correct
        )
        self._session_store.save_context(context)

        # 5. Retourner la réponse structurée
        return ProcessChildMessageResponse(
            response_text=response_text,
            action=action,
            is_correct=is_correct,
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
