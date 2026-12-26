# Devoirs IA - Sessions Endpoints
# Gestion sessions de devoirs

from datetime import datetime, timezone
from typing import Annotated, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.auth import get_current_user
from app.api.v1.interactions import InteractionResponse
from app.database import get_db
from app.models.child import Child
from app.models.session import Session, SessionStatus, Subject
from app.models.user import User

router = APIRouter()


# Schemas
class SessionCreate(BaseModel):
    child_id: UUID
    subject: Subject
    topic: str | None = Field(None, max_length=200)


class SessionUpdate(BaseModel):
    topic: str | None = Field(None, max_length=200)
    status: SessionStatus | None = None


class SessionResponse(BaseModel):
    id: UUID
    child_id: UUID
    subject: Subject
    topic: str | None
    status: SessionStatus
    total_interactions: int
    correct_answers: int
    hints_given: int
    recitations_completed: int
    parent_summary: str | None
    skills_worked: List[str]
    difficulties_noted: List[str]
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: int | None

    model_config = ConfigDict(from_attributes=True)


class SessionWithInteractions(SessionResponse):
    interactions: List["InteractionResponse"] = []


class SessionEndRequest(BaseModel):
    generate_summary: bool = True


SessionWithInteractions.model_rebuild()


# Routes
@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_data: SessionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Démarrer une nouvelle session de devoirs"""
    # Vérifier que l'enfant appartient au parent
    result = await db.execute(
        select(Child).where(
            Child.id == session_data.child_id, Child.parent_id == current_user.id
        )
    )
    child = result.scalar_one_or_none()
    if not child:
        raise HTTPException(status_code=404, detail="Enfant non trouvé")

    session = Session(
        child_id=session_data.child_id,
        subject=session_data.subject,
        topic=session_data.topic,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("", response_model=List[SessionResponse])
async def list_sessions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    child_id: UUID | None = Query(None),
    subject: Subject | None = Query(None),
    status: SessionStatus | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lister les sessions (filtres optionnels)"""
    query = (
        select(Session)
        .join(Child)
        .where(Child.parent_id == current_user.id)
        .order_by(desc(Session.started_at))
        .limit(limit)
        .offset(offset)
    )

    if child_id:
        query = query.where(Session.child_id == child_id)
    if subject:
        query = query.where(Session.subject == subject)
    if status:
        query = query.where(Session.status == status)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Récupérer une session"""
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == session_id, Child.parent_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    return session


@router.get("/{session_id}/full", response_model=SessionWithInteractions)
async def get_session_full(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Récupérer une session avec toutes ses interactions"""
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == session_id, Child.parent_id == current_user.id)
        .options(selectinload(Session.interactions))
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    return session


@router.patch("/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: UUID,
    session_data: SessionUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Modifier une session (sujet, statut)"""
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == session_id, Child.parent_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")

    update_data = session_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(session, field, value)

    await db.commit()
    await db.refresh(session)
    return session


@router.post("/{session_id}/end", response_model=SessionResponse)
async def end_session(
    session_id: UUID,
    request: SessionEndRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Terminer une session et générer résumé parent"""
    result = await db.execute(
        select(Session)
        .join(Child)
        .where(Session.id == session_id, Child.parent_id == current_user.id)
        .options(selectinload(Session.interactions))
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session non trouvée")

    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Session déjà terminée")

    now = datetime.now(timezone.utc)
    started_at = session.started_at
    if started_at.tzinfo is None:
        # SQLite stocke des datetimes naïfs : les considérer en UTC
        started_at = started_at.replace(tzinfo=timezone.utc)
    session.status = SessionStatus.COMPLETED
    session.ended_at = now
    session.duration_seconds = int((now - started_at).total_seconds())

    # TODO: Générer résumé parent via LLM si request.generate_summary
    # Pour MVP : placeholder
    if request.generate_summary:
        session.parent_summary = "Résumé à générer via LLM"
        session.skills_worked = ["Exemple compétence"]
        session.difficulties_noted = ["Exemple difficulté"]

    await db.commit()
    await db.refresh(session)
    return session
