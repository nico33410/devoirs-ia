"""Initial schema for Devoirs IA

Revision ID: 20261218_225000
Revises:
Create Date: 2026-12-18 22:50:00.000000

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "20261218_225000"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum types
    school_level_enum = sa.Enum(
        "CP",
        "CE1",
        "CE2",
        "CM1",
        "CM2",
        "6eme",
        "5eme",
        "4eme",
        "3eme",
        "2nde",
        "1ere",
        "terminale",
        "autre",
        name="school_level_enum",
        native_enum=False,
    )
    school_level_enum.create(op.get_bind(), checkfirst=True)

    session_status_enum = sa.Enum(
        "active",
        "completed",
        "abandoned",
        "paused",
        name="session_status_enum",
        native_enum=False,
    )
    session_status_enum.create(op.get_bind(), checkfirst=True)

    subject_enum = sa.Enum(
        "mathematiques",
        "francais",
        "anglais",
        "histoire",
        "geographie",
        "sciences",
        "physique_chimie",
        "svt",
        "technologie",
        "culture_generale",
        "autre",
        name="subject_enum",
        native_enum=False,
    )
    subject_enum.create(op.get_bind(), checkfirst=True)

    interaction_type_enum = sa.Enum(
        "text",
        "image",
        "audio",
        name="interaction_type_enum",
        native_enum=False,
    )
    interaction_type_enum.create(op.get_bind(), checkfirst=True)

    interaction_source_enum = sa.Enum(
        "child",
        "ai",
        "system",
        name="interaction_source_enum",
        native_enum=False,
    )
    interaction_source_enum.create(op.get_bind(), checkfirst=True)

    alert_category_enum = sa.Enum(
        "sexual",
        "drugs",
        "alcohol",
        "harassment",
        "violence",
        "self_harm",
        "radicalization",
        "other",
        name="alert_category_enum",
        native_enum=False,
    )
    alert_category_enum.create(op.get_bind(), checkfirst=True)

    alert_level_enum = sa.Enum(
        "low",
        "medium",
        "high",
        name="alert_level_enum",
        native_enum=False,
    )
    alert_level_enum.create(op.get_bind(), checkfirst=True)

    alert_status_enum = sa.Enum(
        "new",
        "read",
        "resolved",
        "false_positive",
        name="alert_status_enum",
        native_enum=False,
    )
    alert_status_enum.create(op.get_bind(), checkfirst=True)

    mastery_level_enum = sa.Enum(
        "not_started",
        "in_progress",
        "acquired",
        "mastered",
        "difficult",
        name="mastery_level_enum",
        native_enum=False,
    )
    mastery_level_enum.create(op.get_bind(), checkfirst=True)

    # Users table
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(100), nullable=True),
        sa.Column("is_active", sa.Boolean(), default=True, nullable=False),
        sa.Column("is_verified", sa.Boolean(), default=False, nullable=False),
        sa.Column("is_admin", sa.Boolean(), default=False, nullable=False),
        sa.Column("notification_email", sa.Boolean(), default=True, nullable=False),
        sa.Column("notification_push", sa.Boolean(), default=False, nullable=False),
        sa.Column("notification_webhook_url", sa.Text(), nullable=True),
        sa.Column("alert_threshold", sa.String(20), default="medium", nullable=False),
        sa.Column(
            "digest_frequency", sa.String(20), default="immediate", nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Children table
    op.create_table(
        "children",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "parent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("first_name", sa.String(50), nullable=False),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("school_level", school_level_enum, nullable=True),
        sa.Column("avatar", sa.String(10), nullable=True),
        sa.Column("language", sa.String(10), default="fr", nullable=False),
        sa.Column(
            "preferred_subjects", postgresql.JSONB(), default=list, nullable=False
        ),
        sa.Column(
            "difficulty_preference", sa.String(20), default="adaptive", nullable=False
        ),
        sa.Column("enable_recitation", sa.Boolean(), default=True, nullable=False),
        sa.Column("enable_tts", sa.Boolean(), default=True, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Sessions table
    op.create_table(
        "sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "child_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("subject", subject_enum, nullable=False, index=True),
        sa.Column("topic", sa.String(200), nullable=True),
        sa.Column(
            "status", session_status_enum, default="active", nullable=False, index=True
        ),
        sa.Column("total_interactions", sa.Integer(), default=0, nullable=False),
        sa.Column("correct_answers", sa.Integer(), default=0, nullable=False),
        sa.Column("hints_given", sa.Integer(), default=0, nullable=False),
        sa.Column("recitations_completed", sa.Integer(), default=0, nullable=False),
        sa.Column("parent_summary", sa.Text(), nullable=True),
        sa.Column("skills_worked", postgresql.JSONB(), default=list, nullable=False),
        sa.Column(
            "difficulties_noted", postgresql.JSONB(), default=list, nullable=False
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
    )

    # Interactions table
    op.create_table(
        "interactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("type", interaction_type_enum, nullable=False),
        sa.Column("source", interaction_source_enum, default="child", nullable=False),
        sa.Column("input_text", sa.Text(), nullable=True),
        sa.Column("input_ref", sa.String(500), nullable=True),
        sa.Column("output_text", sa.Text(), nullable=True),
        sa.Column("ocr_confidence", sa.Float(), nullable=True),
        sa.Column("stt_confidence", sa.Float(), nullable=True),
        sa.Column("detected_language", sa.String(10), nullable=True),
        sa.Column("subject_detected", sa.String(50), nullable=True),
        sa.Column("pedagogical_action", sa.String(50), nullable=True),
        sa.Column("is_correct", sa.Boolean(), nullable=True),
        sa.Column("guidance_level", sa.Integer(), nullable=True),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("tokens_input", sa.Integer(), nullable=True),
        sa.Column("tokens_output", sa.Integer(), nullable=True),
        sa.Column("model_used", sa.String(100), nullable=True),
        sa.Column("meta", postgresql.JSONB(), default=dict, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
    )

    # Alerts table
    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "child_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("sessions.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "interaction_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("interactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("category", alert_category_enum, nullable=False, index=True),
        sa.Column("level", alert_level_enum, nullable=False, index=True),
        sa.Column(
            "status", alert_status_enum, default="new", nullable=False, index=True
        ),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("context_before", sa.Text(), nullable=True),
        sa.Column("context_after", sa.Text(), nullable=True),
        sa.Column("detection_method", sa.String(50), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("email_sent", sa.Boolean(), default=False, nullable=False),
        sa.Column("email_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("push_sent", sa.Boolean(), default=False, nullable=False),
        sa.Column("webhook_sent", sa.Boolean(), default=False, nullable=False),
        sa.Column("resolved_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )

    # Composite indexes for alerts
    op.create_index(
        "ix_alerts_child_status_created", "alerts", ["child_id", "status", "created_at"]
    )
    op.create_index("ix_alerts_category_level", "alerts", ["category", "level"])

    # Progressions table
    op.create_table(
        "progressions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "child_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("children.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("subject", subject_enum, nullable=False, index=True),
        sa.Column("notion", sa.String(200), nullable=False, index=True),
        sa.Column(
            "mastery_level", mastery_level_enum, default="not_started", nullable=False
        ),
        sa.Column("confidence_score", sa.Float(), default=0.0, nullable=False),
        sa.Column("total_attempts", sa.Integer(), default=0, nullable=False),
        sa.Column("correct_attempts", sa.Integer(), default=0, nullable=False),
        sa.Column("hints_needed", sa.Integer(), default=0, nullable=False),
        sa.Column("recitations_done", sa.Integer(), default=0, nullable=False),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )

    # Unique constraint for progressions
    op.create_unique_constraint(
        "uq_child_subject_notion", "progressions", ["child_id", "subject", "notion"]
    )
    op.create_index(
        "ix_progression_child_subject_level",
        "progressions",
        ["child_id", "subject", "mastery_level"],
    )


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table("progressions")
    op.drop_table("alerts")
    op.drop_table("interactions")
    op.drop_table("sessions")
    op.drop_table("children")
    op.drop_table("users")

    # Drop enum types
    mastery_level_enum = sa.Enum(name="mastery_level_enum", native_enum=False)
    mastery_level_enum.drop(op.get_bind(), checkfirst=True)

    alert_status_enum = sa.Enum(name="alert_status_enum", native_enum=False)
    alert_status_enum.drop(op.get_bind(), checkfirst=True)

    alert_level_enum = sa.Enum(name="alert_level_enum", native_enum=False)
    alert_level_enum.drop(op.get_bind(), checkfirst=True)

    alert_category_enum = sa.Enum(name="alert_category_enum", native_enum=False)
    alert_category_enum.drop(op.get_bind(), checkfirst=True)

    interaction_source_enum = sa.Enum(name="interaction_source_enum", native_enum=False)
    interaction_source_enum.drop(op.get_bind(), checkfirst=True)

    interaction_type_enum = sa.Enum(name="interaction_type_enum", native_enum=False)
    interaction_type_enum.drop(op.get_bind(), checkfirst=True)

    subject_enum = sa.Enum(name="subject_enum", native_enum=False)
    subject_enum.drop(op.get_bind(), checkfirst=True)

    session_status_enum = sa.Enum(name="session_status_enum", native_enum=False)
    session_status_enum.drop(op.get_bind(), checkfirst=True)

    school_level_enum = sa.Enum(name="school_level_enum", native_enum=False)
    school_level_enum.drop(op.get_bind(), checkfirst=True)
