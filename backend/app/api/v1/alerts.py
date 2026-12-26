# Devoirs IA - Alerts Endpoints
# Gestion alertes sécurité pour parents

from datetime import datetime, timezone
from typing import Annotated, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.models.alert import Alert, AlertCategory, AlertLevel, AlertStatus
from app.models.child import Child
from app.models.user import User

router = APIRouter()


# Schemas
class AlertResponse(BaseModel):
    id: UUID
    child_id: UUID
    session_id: UUID | None
    interaction_id: UUID | None
    category: AlertCategory
    level: AlertLevel
    status: AlertStatus
    excerpt: str
    detection_method: str
    confidence_score: float
    email_sent: bool
    email_sent_at: datetime | None
    resolved_by: UUID | None
    resolved_at: datetime | None
    resolution_note: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AlertUpdate(BaseModel):
    status: AlertStatus | None = None
    resolution_note: str | None = None


class AlertStats(BaseModel):
    total: int
    new: int
    by_category: dict[str, int]
    by_level: dict[str, int]


# Routes
@router.get("", response_model=List[AlertResponse])
async def list_alerts(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    child_id: UUID | None = Query(None),
    category: AlertCategory | None = Query(None),
    level: AlertLevel | None = Query(None),
    status: AlertStatus | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lister les alertes (filtres optionnels)"""
    query = (
        select(Alert)
        .join(Child)
        .where(Child.parent_id == current_user.id)
        .order_by(desc(Alert.created_at))
        .limit(limit)
        .offset(offset)
    )

    if child_id:
        query = query.where(Alert.child_id == child_id)
    if category:
        query = query.where(Alert.category == category)
    if level:
        query = query.where(Alert.level == level)
    if status:
        query = query.where(Alert.status == status)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/stats", response_model=AlertStats)
async def get_alert_stats(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    child_id: UUID | None = Query(None),
):
    """Statistiques alertes pour dashboard"""
    base_query = select(Alert).join(Child).where(Child.parent_id == current_user.id)
    if child_id:
        base_query = base_query.where(Alert.child_id == child_id)

    # Total
    total_result = await db.execute(
        select(func.count()).select_from(base_query.subquery())
    )
    total = total_result.scalar() or 0

    # Nouveaux
    new_result = await db.execute(
        select(func.count()).select_from(
            base_query.where(Alert.status == AlertStatus.NEW).subquery()
        )
    )
    new = new_result.scalar() or 0

    # Par catégorie
    cat_result = await db.execute(
        select(Alert.category, func.count())
        .select_from(base_query.subquery())
        .group_by(Alert.category)
    )
    by_category = {cat.value: count for cat, count in cat_result.all()}

    # Par niveau
    level_result = await db.execute(
        select(Alert.level, func.count())
        .select_from(base_query.subquery())
        .group_by(Alert.level)
    )
    by_level = {level.value: count for level, count in level_result.all()}

    return AlertStats(
        total=total,
        new=new,
        by_category=by_category,
        by_level=by_level,
    )


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Détail d'une alerte"""
    result = await db.execute(
        select(Alert)
        .join(Child)
        .where(Alert.id == alert_id, Child.parent_id == current_user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerte non trouvée")
    return alert


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: UUID,
    alert_data: AlertUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Marquer alerte comme lue/résolue/faux positif"""
    result = await db.execute(
        select(Alert)
        .join(Child)
        .where(Alert.id == alert_id, Child.parent_id == current_user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerte non trouvée")

    update_data = alert_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(alert, field, value)

    if alert.status in (AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE):
        alert.resolved_by = current_user.id
        alert.resolved_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(alert)
    return alert
