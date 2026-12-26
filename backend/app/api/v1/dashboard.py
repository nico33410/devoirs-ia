# Devoirs IA - Dashboard Endpoints
# Statistiques et vue dashboard pour parents

from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.models.alert import Alert
from app.models.child import Child
from app.models.interaction import Interaction
from app.models.session import Session
from app.models.user import User

router = APIRouter()


def _ensure_utc(dt: datetime) -> datetime:
    """
    Normalise un datetime pour comparaison.

    PostgreSQL renvoie des datetimes aware (DateTime(timezone=True)),
    SQLite des datetimes naïfs : sans normalisation, la comparaison
    lève `TypeError: can't compare offset-naive and offset-aware`.
    """
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


@router.get("/overview")
async def dashboard_overview(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Vue d'ensemble du dashboard parent"""
    # Récupérer les enfants de l'utilisateur
    result = await db.execute(select(Child).where(Child.parent_id == current_user.id))
    children = result.scalars().all()

    child_ids = [c.id for c in children]

    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    total_sessions = 0
    total_sessions_today = 0
    total_sessions_week = 0
    total_sessions_month = 0
    total_interactions = 0
    alerts_unread = 0

    if child_ids:
        # Sessions
        sessions_result = await db.execute(
            select(Session).where(Session.child_id.in_(child_ids))
        )
        sessions = sessions_result.scalars().all()
        total_sessions = len(sessions)
        total_sessions_today = len(
            [
                s
                for s in sessions
                if s.started_at and _ensure_utc(s.started_at) >= today_start
            ]
        )
        total_sessions_week = len(
            [
                s
                for s in sessions
                if s.started_at and _ensure_utc(s.started_at) >= week_start
            ]
        )
        total_sessions_month = len(
            [
                s
                for s in sessions
                if s.started_at and _ensure_utc(s.started_at) >= month_start
            ]
        )

        # Interactions
        interactions_result = await db.execute(
            select(Interaction).where(
                Interaction.session_id.in_([s.id for s in sessions])
            )
        )
        total_interactions = len(interactions_result.scalars().all())

        # Alertes non lues
        alerts_result = await db.execute(
            select(Alert).where(
                and_(Alert.child_id.in_(child_ids), Alert.status == "new")
            )
        )
        alerts_unread = len(alerts_result.scalars().all())

    return {
        "total_children": len(children),
        "total_sessions": total_sessions,
        "total_sessions_today": total_sessions_today,
        "total_sessions_week": total_sessions_week,
        "total_sessions_month": total_sessions_month,
        "total_interactions": total_interactions,
        "alerts_unread": alerts_unread,
    }


@router.get("/progress/{child_id}")
async def child_progress(
    child_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Progression détaillée d'un enfant"""
    result = await db.execute(
        select(Child).where(
            and_(Child.id == child_id, Child.parent_id == current_user.id)
        )
    )
    child = result.scalar_one_or_none()
    if not child:
        raise HTTPException(status_code=404, detail="Enfant non trouvé")

    sessions_result = await db.execute(
        select(Session).where(Session.child_id == child_id)
    )
    sessions = sessions_result.scalars().all()

    return {
        "child_id": str(child.id),
        "first_name": child.first_name,
        "total_sessions": len(sessions),
        "total_interactions": getattr(child, "total_interactions", 0),
        "current_streak": getattr(child, "current_streak", 0),
    }


@router.get("/subject-progress/{child_id}")
async def subject_progress(
    child_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Progression par matière"""
    result = await db.execute(
        select(Child).where(
            and_(Child.id == child_id, Child.parent_id == current_user.id)
        )
    )
    child = result.scalar_one_or_none()
    if not child:
        raise HTTPException(status_code=404, detail="Enfant non trouvé")

    return [
        {"subject": "Mathématiques", "progress": 65},
        {"subject": "Français", "progress": 45},
        {"subject": "Histoire", "progress": 30},
        {"subject": "Sciences", "progress": 55},
    ]
