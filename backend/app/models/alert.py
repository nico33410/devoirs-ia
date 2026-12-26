# Devoirs IA - Modèle Alert (Alerte sécurité parent)

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.child import Child


class AlertCategory(str, enum.Enum):
    SEXUAL = "sexual"
    DRUGS = "drugs"
    ALCOHOL = "alcohol"
    HARASSMENT = "harassment"
    VIOLENCE = "violence"
    SELF_HARM = "self_harm"
    RADICALIZATION = "radicalization"
    OTHER = "other"


class AlertLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AlertStatus(str, enum.Enum):
    NEW = "new"
    READ = "read"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class Alert(Base):
    """Alerte de sécurité générée par la modération"""

    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("children.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    interaction_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interactions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Classification
    category: Mapped[AlertCategory] = mapped_column(
        SQLEnum(AlertCategory, native_enum=False),
        nullable=False,
        index=True,
    )
    level: Mapped[AlertLevel] = mapped_column(
        SQLEnum(AlertLevel, native_enum=False),
        nullable=False,
        index=True,
    )
    status: Mapped[AlertStatus] = mapped_column(
        SQLEnum(AlertStatus, native_enum=False),
        default=AlertStatus.NEW,
        nullable=False,
        index=True,
    )

    # Contenu détecté (anonymisé pour logs)
    excerpt: Mapped[str] = mapped_column(
        Text, nullable=False
    )  # Extrait déclencheur (max 500 chars)
    context_before: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    context_after: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Détails techniques
    detection_method: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # regex|llama_guard|llm_judge|ensemble
    confidence_score: Mapped[float] = mapped_column(nullable=False)  # 0.0-1.0
    model_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Notification
    email_sent: Mapped[bool] = mapped_column(default=False)
    email_sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    push_sent: Mapped[bool] = mapped_column(default=False)
    webhook_sent: Mapped[bool] = mapped_column(default=False)

    # Résolution
    resolved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )  # Parent ID
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relations
    child: Mapped["Child"] = relationship(
        "Child", back_populates="alerts", lazy="selectin"
    )

    # Index composites pour requêtes fréquentes
    __table_args__ = (
        Index("ix_alerts_child_status_created", "child_id", "status", "created_at"),
        Index("ix_alerts_category_level", "category", "level"),
    )

    def __repr__(self) -> str:
        return f"<Alert(id={self.id}, child_id={self.child_id}, category={self.category}, level={self.level}, status={self.status})>"
