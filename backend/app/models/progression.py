# Devoirs IA - Modèle Progression (Suivi apprentissage enfant)

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import Float, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.session import Subject

if TYPE_CHECKING:
    from app.models.child import Child


class MasteryLevel(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    ACQUIRED = "acquired"
    MASTERED = "mastered"
    DIFFICULT = "difficult"


class Progression(Base):
    """Suivi de progression par matière/notion pour un enfant"""

    __tablename__ = "progressions"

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
    subject: Mapped[Subject] = mapped_column(
        SQLEnum(Subject, native_enum=False),
        nullable=False,
        index=True,
    )
    notion: Mapped[str] = mapped_column(
        String(200), nullable=False, index=True
    )  # Ex: "Table de 7", "Passé composé", "Capitales européennes"

    # Niveau de maîtrise
    mastery_level: Mapped[MasteryLevel] = mapped_column(
        SQLEnum(MasteryLevel, native_enum=False),
        default=MasteryLevel.NOT_STARTED,
        nullable=False,
    )
    confidence_score: Mapped[float] = mapped_column(
        Float, default=0.0
    )  # 0.0-1.0, score interne

    # Statistiques
    total_attempts: Mapped[int] = mapped_column(default=0)
    correct_attempts: Mapped[int] = mapped_column(default=0)
    hints_needed: Mapped[int] = mapped_column(default=0)
    recitations_done: Mapped[int] = mapped_column(default=0)

    # Dernière activité
    last_activity_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    # Métadonnées
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relations
    child: Mapped["Child"] = relationship(
        "Child", back_populates="progressions", lazy="selectin"
    )

    # Contraintes
    __table_args__ = (
        UniqueConstraint(
            "child_id", "subject", "notion", name="uq_child_subject_notion"
        ),
        Index(
            "ix_progression_child_subject_level", "child_id", "subject", "mastery_level"
        ),
    )

    @property
    def success_rate(self) -> float:
        if self.total_attempts == 0:
            return 0.0
        return self.correct_attempts / self.total_attempts

    def __repr__(self) -> str:
        return f"<Progression(child_id={self.child_id}, subject={self.subject}, notion={self.notion}, level={self.mastery_level})>"
