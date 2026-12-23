# Devoirs IA - Interactions Endpoints
# Gestion échanges enfant-IA (texte, image, audio)

from typing import Annotated, AsyncGenerator, List
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.models.child import Child
from app.models.session import Session
from app.models.interaction import Interaction, InteractionType, InteractionSource
from app.models.user import User
from app.infrastructure.pedagogical import NVIDIAAdapter
from app.services.nvidia_client import get_nvidia_client
from app.services.pedagogical_agent import PedagogicalAgent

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

    class Config:
        from_attributes = True


class TextInteractionRequest(BaseModel):
    session_id: UUID
    message: str = Field(..., min_length=1, max_length=5000)


class TextInteractionResponse(BaseModel):
    interaction: InteractionResponse
    ai_response: str
    pedagogical_action: str
    is_correct: bool | None


# Dependency pour agent pédagogique
async def get_pedagogical_agent() -> PedagogicalAgent:
    client = get_nvidia_client()
    return PedagogicalAgent(llm_port=NVIDIAAdapter(client))


# Dependency pour prompt builder (streaming)
async def get_pedagogical_prompt_builder() -> PedagogicalPromptBuilder:
    return PedagogicalPromptBuilder()


# Routes
@router.post("/text", response_model=TextInteractionResponse)
async def create_text_interaction(
    request: TextInteractionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)],
):
    """Enfant envoie un message texte - IA répond pédagogiquement"""
    # Vérifier session
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == request.session_id, Child.parent_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")

    if session.status != "active":
        raise HTTPException(status_code=400, detail="Session non active")

    # Sauvegarder interaction enfant
    child_interaction = Interaction(
        session_id=request.session_id,
        type=InteractionType.TEXT,
        source=InteractionSource.CHILD,
        input_text=request.message,
    )
    db.add(child_interaction)

    # Générer réponse IA via agent pédagogique
    ai_response, pedagogical_action, is_correct = await agent.process_message(
        message=request.message,
        session_id=request.session_id,
        child_id=session.child_id,
        subject=session.subject.value,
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
    session.total_interactions += 2
    if is_correct:
        session.correct_answers += 1
    if pedagogical_action == "hint":
        session.hints_given += 1
    if pedagogical_action == "recitation":
        session.recitations_completed += 1

    await db.commit()
    await db.refresh(child_interaction)
    await db.refresh(ai_interaction)

    return TextInteractionResponse(
        interaction=ai_interaction,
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
    adapter: Annotated[NVIDIAAdapter, Depends(lambda: NVIDIAAdapter(get_nvidia_client()))],
    prompt_builder: Annotated[PedagogicalPromptBuilder, Depends(get_pedagogical_prompt_builder)],
):
    """Enfant envoie un message texte - IA répond en streaming SSE"""
    # Vérifier session
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == request.session_id, Child.parent_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")

    if session.status != "active":
        raise HTTPException(status_code=400, detail="Session non active")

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

    # Construire les messages pour le LLM
    messages = agent.build_messages(
        message=request.message,
        session_id=str(request.session_id),
        child_id=str(session.child_id),
        subject=session.subject.value,
    )

    # Générateur de streaming SSE
    async def event_generator() -> AsyncGenerator[str, None]:
        full_response = ""
        try:
            stream = await adapter.chat_completion(
                messages=messages,
                temperature=0.7,
                max_tokens=500,
                stream=True,
            )
            async for chunk in stream:
                token = chunk.get("content", "")
                if token:
                    full_response += token
                    yield f"data: {token}\n\n"

            # Sauvegarder interaction IA complète après le stream
            ai_interaction = Interaction(
                session_id=request.session_id,
                type=InteractionType.TEXT,
                source=InteractionSource.AI,
                output_text=full_response,
            )
            db.add(ai_interaction)

            # Mettre à jour compteurs session
            session.total_interactions += 2
            await db.commit()
            await db.refresh(ai_interaction)

            yield f"data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR: {str(e)}]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@router.post("/image", response_model=TextInteractionResponse)
async def create_image_interaction(
    session_id: UUID = Form(...),
    file: UploadFile = File(...),
    current_user: Annotated[User, Depends(get_current_user)] = Depends(),
    db: Annotated[AsyncSession, Depends(get_db)] = Depends(),
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)] = Depends(),
):
    """Enfant envoie une photo de devoirs - OCR + IA répond"""
    # TODO: Implémenter OCR + queue async
    raise HTTPException(status_code=501, detail="OCR non implémenté - Phase 3")


@router.post("/audio", response_model=TextInteractionResponse)
async def create_audio_interaction(
    session_id: UUID = Form(...),
    file: UploadFile = File(...),
    current_user: Annotated[User, Depends(get_current_user)] = Depends(),
    db: Annotated[AsyncSession, Depends(get_db)] = Depends(),
    agent: Annotated[PedagogicalAgent, Depends(get_pedagogical_agent)] = Depends(),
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