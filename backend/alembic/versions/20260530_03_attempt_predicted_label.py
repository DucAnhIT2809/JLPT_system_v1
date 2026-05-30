"""add predicted labels to question attempts

Revision ID: 20260530_03
Revises: 20260524_02
Create Date: 2026-05-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260530_03"
down_revision: Union[str, Sequence[str], None] = "20260524_02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("question_attempts", sa.Column("predicted_label", sa.String(length=20), nullable=True))
    op.add_column("question_attempts", sa.Column("label_confidence", sa.Float(), nullable=True))
    op.create_index("ix_question_attempts_predicted_label", "question_attempts", ["predicted_label"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_question_attempts_predicted_label", table_name="question_attempts")
    op.drop_column("question_attempts", "label_confidence")
    op.drop_column("question_attempts", "predicted_label")
