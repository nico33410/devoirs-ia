# Devoirs IA - Children Endpoints
# Gestion profils enfants (création, liste, modification)

from datetime import datetime
from typing import Annotated, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.models.child import Child, SchoolLevel
from app.models.user import User

router = APIRouter()


# Schemas
class ChildCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=50)
    age: int | None = Field(None, ge=3, le=18)
    school_level: SchoolLevel | None = None
    avatar: str | None = Field(None, max_length=10)
    preferred_subjects: List[str] = []
    difficulty_preference: str = "adaptive"
    enable_recitation: bool = True
    enable_tts: bool = True


class ChildUpdate(BaseModel):
    first_name: str | None = Field(None, min_length=1, max_length=50)
    age: int | None = Field(None, ge=3, le=18)
    school_level: SchoolLevel | None = None
    avatar: str | None = Field(None, max_length=10)
    preferred_subjects: List[str] | None = None
    difficulty_preference: str | None = None
    enable_recitation: bool | None = None
    enable_tts: bool | None = None


class ChildResponse(BaseModel):
    id: UUID
    first_name: str
    age: int | None
    school_level: SchoolLevel | None
    avatar: str | None
    language: str
    preferred_subjects: List[str]
    difficulty_preference: str
    enable_recitation: bool
    enable_tts: bool
    created_at: datetime
    last_active_at: datetime | None
    child_code: str

    class Config:
        from_attributes = True


class ChildWithStats(ChildResponse):
    total_sessions: int = 0
    total_interactions: int = 0
    current_streak: int = 0


# Routes
@router.post("", response_model=ChildResponse, status_code=status.HTTP_201_CREATED)
async def create_child(
    child_data: ChildCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Créer un profil enfant"""
    child = Child(
        parent_id=current_user.id,
        **child_data.model_dump(),
    )
    db.add(child)
    await db.commit()
    await db.refresh(child)
    return child


@router.get("", response_model=List[ChildWithStats])
async def list_children(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Lister tous les enfants du parent connecté"""
    from sqlalchemy import func
    from app.models.session import Session
    from app.models.interaction import Interaction

    result = await db.execute(
        select(Child)
        .where(Child.parent_id == current_user.id)
        .options(selectinload(Child.sessions))
    )
    children = result.scalars().all()

    # Enrichir avec stats (simplifié pour MVP)
    enriched = []
    for child in children:
        stats = ChildWithStats.model_validate(child)
        stats.total_sessions = len(child.sessions)
        stats.total_interactions = sum(s.total_interactions for s in child.sessions)
        enriched.append(stats)

    return enriched


@router.get("/{child_id}", response_model=ChildResponse)
async def get_child(
    child_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Récupérer un enfant spécifique"""
    result = await db.execute(
        select(Child).where(Child.id == child_id, Child.parent_id == current_user.id)
    )
    child = result.scalar_one_or_none()
    if not child:
        raise HTTPException(status_code=404, detail="Enfant non trouvé")
    return child


@router.patch("/{child_id}", response_model=ChildResponse)
async def update_child(
    child_id: UUID,
    child_data: ChildUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Modifier un profil enfant"""
    result = await db.execute(
        select(Child).where(Child.id == child_id, Child.parent_id == current_user.id)
    )
    child = result.scalar_one_or_none()
    if not child:
        raise HTTPException(status_code=404, detail="Enfant non trouvé")

    update_data = child_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(child, field, value)

    await db.commit()
    await db.refresh(child)
    return child


@router.delete("/{child_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_child(
    child_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Supprimer un profil enfant (cascade supprime sessions, alertes, etc.)"""
    result = await db.execute(
        select(Child).where(Child.id == child_id, Child.parent_id == current_user.id)
    )
    child = result.scalar_one_or_none()
    if not child:
        raise HTTPException(status_code=404, detail="Enfant non trouvé")

    await db.delete(child)
    await db.commit()