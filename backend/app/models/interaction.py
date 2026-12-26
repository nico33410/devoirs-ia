# Devoirs IA - Modèle Interaction (Échange unique enfant-IA)

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, Optional

from sqlalchemy import JSON, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.session import Session


class InteractionType(str, enum.Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"


class InteractionSource(str, enum.Enum):
    CHILD = "child"
    AI = "ai"
    SYSTEM = "system"


class Interaction(Base):
    """Une interaction unique dans une session (entrée enfant ou réponse IA)"""

    __tablename__ = "interactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[InteractionType] = mapped_column(
        SQLEnum(InteractionType, native_enum=False),
        nullable=False,
    )
    source: Mapped[InteractionSource] = mapped_column(
        SQLEnum(InteractionSource, native_enum=False),
        default=InteractionSource.CHILD,
        nullable=False,
    )

    # Contenu
    input_text: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # Texte original (OCR/STT/texte)
    input_ref: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True
    )  # Chemin fichier uploadé
    output_text: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # Réponse IA

    # Métadonnées traitées
    ocr_confidence: Mapped[Optional[float]] = mapped_column(nullable=True)
    stt_confidence: Mapped[Optional[float]] = mapped_column(nullable=True)
    detected_language: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    subject_detected: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Pédagogie
    pedagogical_action: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )  # question|hint|validation|recitation|encouragement
    is_correct: Mapped[Optional[bool]] = mapped_column(
        nullable=True
    )  # Si réponse enfant validée
    guidance_level: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )  # 1=très guidé ... 5=autonome

    # Métriques
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tokens_input: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    model_used: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Métadonnées brutes (extensible)
    meta: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    # Relations
    session: Mapped["Session"] = relationship(
        "Session", back_populates="interactions", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Interaction(id={self.id}, session_id={self.session_id}, type={self.type}, source={self.source})>"
