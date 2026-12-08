"""create governed Phase 6 memory tables

The memory backend is separate from runtime_snapshots so retention, inspection,
invalidation and restoration can be controlled independently. Payloads remain
versioned Pydantic JSON documents; SQL columns provide stable identifiers and
idempotency keys only.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_1400"
down_revision = "20260726_2300"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ciel_memory_records",
        sa.Column("record_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("extraction_key", sa.String(length=256), nullable=False, unique=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_ciel_memory_records_created_at", "ciel_memory_records", ["created_at"])
    op.create_table(
        "ciel_memory_episodes",
        sa.Column("episode_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mission_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_ciel_memory_episodes_mission_id", "ciel_memory_episodes", ["mission_id"])
    op.create_table(
        "ciel_memory_lessons",
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("extraction_key", sa.String(length=256), nullable=False, unique=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_ciel_memory_lessons_created_at", "ciel_memory_lessons", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_ciel_memory_lessons_created_at", table_name="ciel_memory_lessons")
    op.drop_table("ciel_memory_lessons")
    op.drop_index("ix_ciel_memory_episodes_mission_id", table_name="ciel_memory_episodes")
    op.drop_table("ciel_memory_episodes")
    op.drop_index("ix_ciel_memory_records_created_at", table_name="ciel_memory_records")
    op.drop_table("ciel_memory_records")
