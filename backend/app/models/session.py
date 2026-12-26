# Devoirs IA - Modèle Session (Session de devoirs)

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import JSON, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.child import Child
    from app.models.interaction import Interaction


class SessionStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    PAUSED = "paused"


class Subject(str, enum.Enum):
    MATHEMATIQUES = "mathematiques"
    FRANCAIS = "francais"
    ANGLAIS = "anglais"
    HISTOIRE = "histoire"
    GEOGRAPHIE = "geographie"
    SCIENCES = "sciences"
    PHYSIQUE_CHIMIE = "physique_chimie"
    SVT = "svt"
    TECHNOLOGIE = "technologie"
    CULTURE_GENERALE = "culture_generale"
    AUTRE = "autre"


class Session(Base):
    """Session de devoirs d'un enfant"""

    __tablename__ = "sessions"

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
    topic: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True
    )  # Sujet précis (ex: "Tables de multiplication")
    status: Mapped[SessionStatus] = mapped_column(
        SQLEnum(SessionStatus, native_enum=False),
        default=SessionStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # Progression
    total_interactions: Mapped[int] = mapped_column(Integer, default=0)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0)
    hints_given: Mapped[int] = mapped_column(Integer, default=0)
    recitations_completed: Mapped[int] = mapped_column(Integer, default=0)

    # Résumé pour parent (généré par LLM à la fin)
    parent_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    skills_worked: Mapped[List[str]] = mapped_column(JSON, default=list)
    difficulties_noted: Mapped[List[str]] = mapped_column(JSON, default=list)

    # Timing
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relations
    child: Mapped["Child"] = relationship(
        "Child", back_populates="sessions", lazy="selectin"
    )
    interactions: Mapped[list["Interaction"]] = relationship(
        "Interaction",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Interaction.created_at",
    )

    def __repr__(self) -> str:
        return f"<Session(id={self.id}, child_id={self.child_id}, subject={self.subject}, status={self.status})>"
