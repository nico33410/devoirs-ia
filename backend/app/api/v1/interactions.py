# Devoirs IA - Interactions Endpoints
# Gestion échanges enfant-IA (texte, image, audio)

from datetime import datetime
from typing import Annotated, AsyncGenerator, List, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from openai import OpenAIError
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.application.pedagogical.process_child_message import EMPTY_RESPONSE_FALLBACK
from app.config import settings
from app.database import get_db
from app.infrastructure.pedagogical import OpenAICompatibleAdapter
from app.models.child import Child
from app.models.interaction import Interaction, InteractionSource, InteractionType
from app.models.session import Session, SessionStatus
from app.models.user import User
from app.services.pedagogical_agent import PedagogicalAgent

logger = structlog.get_logger()

router = APIRouter()


# Schemas
class InteractionResponse(BaseModel):
    id: UUID
    session_id: UUID
    type: InteractionType
    source: InteractionSource
    input_text: str | None
    input_ref: str | None
    output_text: str | None
    pedagogical_action: str | None
    is_correct: bool | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TextInteractionRequest(BaseModel):
    session_id: UUID
    message: str = Field(..., min_length=1, max_length=5000)


class TextInteractionResponse(BaseModel):
    interaction: InteractionResponse
    ai_response: str
    pedagogical_action: str
    is_correct: bool | None


# Dependency pour agent pédagogique
_agent: Optional[PedagogicalAgent] = None


def get_pedagogical_agent() -> PedagogicalAgent:
    """
    Agent pédagogique (singleton paresseux).

    IMPORTANT : une instance unique est partagée entre les requêtes pour que
    le contexte de session (historique de conversation, fading) survive
    d'un tour à l'autre. Créer un agent par requête réinitialiserait
    silencieusement l'historique (InMemorySessionStore est par instance).
    """
    global _agent
    if _agent is None:
        # Injection par défaut : OpenAICompatibleAdapter + InMemorySessionStore (MVP).
        _agent = PedagogicalAgent()
    return _agent


def get_llm_adapter() -> OpenAICompatibleAdapter:
    """
    Adaptateur LLM pour le streaming (fournisseur compatible OpenAI,
    singleton côté client).

    Passe par une fonction (et non Depends(OpenAICompatibleAdapter)) :
    FastAPI introspecterait le constructeur de la classe et rejetterait
    le paramètre `client: Optional[LLMClient]` comme champ Pydantic.
    """
    return OpenAICompatibleAdapter()


# Helpers
async def _get_active_session(
    db: AsyncSession, session_id: UUID, parent_id: UUID
) -> Session:
    """Charge une session vérifiée : appartient au parent et est active."""
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == session_id, Child.parent_id == parent_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Session non active")
    return session


def _update_session_counters(
    session: Session, pedagogical_action: str, is_correct: Optional[bool]
) -> None:
    """Met à jour les compteurs d'une session après un échange enfant/IA."""
    session.total_interactions += 2
    if is_correct:
        session.correct_answers += 1
    if pedagogical_action == "hint":
        session.hints_given += 1
    if pedagogical_action == "recitation":
        session.recitations_completed += 1


# Routes
@router.post("/text", response_model=TextInteractionResponse)
async def create_text_interaction(
    request: TextInteractionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)],
):
    """Enfant envoie un message texte - IA répond pédagogiquement"""
    session = await _get_active_session(db, request.session_id, current_user.id)

    # Sauvegarder interaction enfant
    child_interaction = Interaction(
        session_id=request.session_id,
        type=InteractionType.TEXT,
        source=InteractionSource.CHILD,
        input_text=request.message,
    )
    db.add(child_interaction)

    # Générer réponse IA via agent pédagogique
    try:
        ai_response, pedagogical_action, is_correct = await agent.process_message(
            message=request.message,
            session_id=str(request.session_id),
            child_id=str(session.child_id),
            subject=session.subject.value,
        )
    except OpenAIError as e:
        # Panne du service IA (modèle EOL, quota, réseau) : HTTPException
        # passe par le middleware interne (en-têtes CORS présents, message
        # lisible) — une exception non gérée donnerait un 500 opaque au navigateur.
        logger.error(
            "ia_service_unavailable", error=str(e), session_id=str(request.session_id)
        )
        raise HTTPException(
            status_code=502,
            detail="Le service IA est momentanément indisponible. Réessaie dans un instant !",
        )

    # Sauvegarder interaction IA
    ai_interaction = Interaction(
        session_id=request.session_id,
        type=InteractionType.TEXT,
        source=InteractionSource.AI,
        output_text=ai_response,
        pedagogical_action=pedagogical_action,
        is_correct=is_correct,
    )
    db.add(ai_interaction)

    # Mettre à jour compteurs session
    _update_session_counters(session, pedagogical_action, is_correct)

    await db.commit()
    await db.refresh(child_interaction)
    await db.refresh(ai_interaction)

    return TextInteractionResponse(
        interaction=InteractionResponse.model_validate(ai_interaction),
        ai_response=ai_response,
        pedagogical_action=pedagogical_action,
        is_correct=is_correct,
    )


@router.post("/text/stream")
async def create_text_interaction_stream(
    request: TextInteractionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)],
    adapter: Annotated[OpenAICompatibleAdapter, Depends(get_llm_adapter)],
):
    """Enfant envoie un message texte - IA répond en streaming SSE"""
    session = await _get_active_session(db, request.session_id, current_user.id)

    # Sauvegarder interaction enfant
    child_interaction = Interaction(
        session_id=request.session_id,
        type=InteractionType.TEXT,
        source=InteractionSource.CHILD,
        input_text=request.message,
    )
    db.add(child_interaction)
    await db.commit()
    await db.refresh(child_interaction)

    # Construire les messages pour le LLM (contexte session + fading inclus)
    session_id = str(request.session_id)
    child_id = str(session.child_id)
    messages = agent.build_messages(
        message=request.message,
        session_id=session_id,
        child_id=child_id,
        subject=session.subject.value,
    )

    # Générateur de streaming SSE
    async def event_generator() -> AsyncGenerator[str, None]:
        full_response = ""
        try:
            async for chunk in adapter.stream_completion(
                messages=messages,
                # Budget/température via config (LLM_MAX_TOKENS / LLM_TEMPERATURE) ;
                # défaut 3000 (validé 2026-12-28) : 500 puis 1500 épuisaient les
                # modèles de raisonnement en réflexion interne → flux vide (G-2-2).
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
            ):
                token = chunk.get("content", "")
                if token:
                    full_response += token
                    yield f"data: {token}\n\n"

            if not full_response.strip():
                # Réponse vide : message de repli amical plutôt qu'un flux muet.
                full_response = EMPTY_RESPONSE_FALLBACK
                yield f"data: {full_response}\n\n"

            # Analyser la réponse complète et sauvegarder le contexte de
            # session (historique + fading) — équivalent du mode non streaming.
            pedagogical_action, is_correct = agent.finalize_stream(
                message=request.message,
                session_id=session_id,
                child_id=child_id,
                subject=session.subject.value,
                full_response=full_response,
            )

            # Sauvegarder interaction IA complète + compteurs session
            ai_interaction = Interaction(
                session_id=request.session_id,
                type=InteractionType.TEXT,
                source=InteractionSource.AI,
                output_text=full_response,
                pedagogical_action=pedagogical_action,
                is_correct=is_correct,
            )
            db.add(ai_interaction)
            _update_session_counters(session, pedagogical_action, is_correct)
            await db.commit()

            yield "data: [DONE]\n\n"
        except Exception as e:
            # Ne pas fuiter les détails internes au client (enfant) : log + message générique
            logger.error(
                "interaction_stream_failed", error=str(e), session_id=session_id
            )
            yield "data: [ERROR]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@router.post("/image", response_model=TextInteractionResponse)
async def create_image_interaction(
    session_id: Annotated[UUID, Form()],
    file: Annotated[UploadFile, File()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)],
):
    """Enfant envoie une photo de devoirs - OCR + IA répond"""
    # TODO: Implémenter OCR + queue async
    raise HTTPException(status_code=501, detail="OCR non implémenté - Phase 3")


@router.post("/audio", response_model=TextInteractionResponse)
async def create_audio_interaction(
    session_id: Annotated[UUID, Form()],
    file: Annotated[UploadFile, File()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)],
):
    """Enfant envoie audio - STT + IA répond"""
    # TODO: Implémenter STT + queue async
    raise HTTPException(status_code=501, detail="STT non implémenté - Phase 3")


@router.get("/session/{session_id}", response_model=List[InteractionResponse])
async def list_session_interactions(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 100,
    offset: int = 0,
):
    """Lister interactions d'une session"""
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == session_id, Child.parent_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")

    result = await db.execute(
        select(Interaction)
        .where(Interaction.session_id == session_id)
        .order_by(Interaction.created_at)
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()
