"""add child_code column to children table

Revision ID: 20261223_000000
Revises: 20261220_143000
Create Date: 2026-12-23 00:00:00.000000

"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "20261223_000000"
down_revision = "20261220_143000"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add child_code column to children table
    op.add_column(
        "children",
        sa.Column(
            "child_code",
            sa.String(32),
            nullable=False,
            unique=True,
            index=True,
            server_default="",
        ),
    )

    # Generate unique codes for existing children
    # This is a placeholder - in reality you'd generate unique codes for each existing child
    op.execute(
        """
        UPDATE children 
        SET child_code = 'CHILD_' || substr(md5(random()::text || clock_timestamp()::text), 1, 24)
        WHERE child_code = ''
    """
    )


def downgrade() -> None:
    # Remove child_code column
    op.drop_column("children", "child_code")
