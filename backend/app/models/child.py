# Devoirs IA - Modèle Child (Enfant)

import enum
import secrets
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
    from app.models.alert import Alert
    from app.models.progression import Progression
    from app.models.session import Session
    from app.models.user import User


class SchoolLevel(str, enum.Enum):
    """Niveau scolaire français"""

    CP = "CP"
    CE1 = "CE1"
    CE2 = "CE2"
    CM1 = "CM1"
    CM2 = "CM2"
    SIXIEME = "6eme"
    CINQUIEME = "5eme"
    QUATRIEME = "4eme"
    TROISIEME = "3eme"
    SECONDE = "2nde"
    PREMIERE = "1ere"
    TERMINALE = "terminale"
    AUTRE = "autre"


class Child(Base):
    """Profil enfant lié à un parent"""

    __tablename__ = "children"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    parent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    school_level: Mapped[Optional[SchoolLevel]] = mapped_column(
        SQLEnum(SchoolLevel, native_enum=False),
        nullable=True,
    )
    avatar: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )  # Emoji ou code
    language: Mapped[str] = mapped_column(String(10), default="fr")

    # Code d'accès unique pour l'enfant (QR/URL) - généré automatiquement
    child_code: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False,
        default=lambda: secrets.token_urlsafe(16),
        index=True,
    )

    # Préférences pédagogiques
    preferred_subjects: Mapped[List[str]] = mapped_column(JSON, default=list)
    difficulty_preference: Mapped[str] = mapped_column(
        String(20), default="adaptive"
    )  # easy|medium|hard|adaptive
    enable_recitation: Mapped[bool] = mapped_column(default=True)
    enable_tts: Mapped[bool] = mapped_column(default=True)

    # Métadonnées
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    last_active_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relations
    parent: Mapped["User"] = relationship(
        "User",
        back_populates="children",
        lazy="selectin",
    )
    sessions: Mapped[list["Session"]] = relationship(
        "Session",
        back_populates="child",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    alerts: Mapped[list["Alert"]] = relationship(
        "Alert",
        back_populates="child",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    progressions: Mapped[list["Progression"]] = relationship(
        "Progression",
        back_populates="child",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<Child(id={self.id}, name={self.first_name}, parent_id={self.parent_id})>"
        )
