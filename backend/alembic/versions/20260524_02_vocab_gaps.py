"""add learner_vocab_gaps

Revision ID: 20260524_02
Revises: 20260520_01
Create Date: 2026-05-24
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260524_02"
down_revision: Union[str, Sequence[str], None] = "20260520_01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "learner_vocab_gaps",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("word", sa.String(length=100), nullable=False),
        sa.Column("jlpt_level", sa.String(length=2), nullable=False, server_default="N3"),
        sa.Column("note", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id", "word"),
    )


def downgrade() -> None:
    op.drop_table("learner_vocab_gaps")
