"""initial schema

Revision ID: 20260520_01
Revises:
Create Date: 2026-05-20
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260520_01"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="learner"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=False)

    op.create_table(
        "learner_profiles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("target_level", sa.String(length=2), nullable=False, server_default="N3"),
        sa.Column("exam_date", sa.Date(), nullable=True),
        sa.Column("onboarding_done", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "question_bank",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("choice_0", sa.String(length=100), nullable=False),
        sa.Column("choice_1", sa.String(length=100), nullable=False),
        sa.Column("choice_2", sa.String(length=100), nullable=False),
        sa.Column("choice_3", sa.String(length=100), nullable=False),
        sa.Column("correct_index", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=20), nullable=False),
        sa.Column("level", sa.String(length=2), nullable=False),
        sa.Column("difficulty_score", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("source_id", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_question_bank_label", "question_bank", ["label"], unique=False)
    op.create_index("ix_question_bank_level", "question_bank", ["level"], unique=False)

    op.create_table(
        "generated_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("choices", sa.JSON(), nullable=False),
        sa.Column("correct_index", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=20), nullable=False),
        sa.Column("level", sa.String(length=2), nullable=False),
        sa.Column("difficulty_score", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("triggered_by_plan_id", sa.Uuid(), nullable=True),
        sa.Column("target_label", sa.String(length=20), nullable=True),
        sa.Column("target_level", sa.String(length=2), nullable=True),
        sa.Column("validation_status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_generated_questions_label", "generated_questions", ["label"], unique=False)
    op.create_index("ix_generated_questions_level", "generated_questions", ["level"], unique=False)

    op.create_table(
        "diagnostic_blueprints",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("level", sa.String(length=2), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_diagnostic_blueprints_level", "diagnostic_blueprints", ["level"], unique=False)

    op.create_table(
        "study_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("session_type", sa.String(length=20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_count", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_study_sessions_user_id", "study_sessions", ["user_id"], unique=False)

    op.create_table(
        "question_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=True),
        sa.Column("generated_qid", sa.Uuid(), nullable=True),
        sa.Column("selected_index", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("label", sa.String(length=20), nullable=False),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("answered_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["study_sessions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_question_attempts_label", "question_attempts", ["label"], unique=False)
    op.create_index("ix_question_attempts_user_id", "question_attempts", ["user_id"], unique=False)

    op.create_table(
        "learner_label_stats",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(length=20), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_rate", sa.Float(), nullable=False, server_default="0"),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id", "label"),
    )

    op.create_table(
        "practice_plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reason", sa.String(length=30), nullable=False),
        sa.Column("target_count", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("label_quota", sa.JSON(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_practice_plans_user_id", "practice_plans", ["user_id"], unique=False)

    op.create_table(
        "practice_plan_items",
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=True),
        sa.Column("generated_qid", sa.Uuid(), nullable=True),
        sa.Column("label", sa.String(length=20), nullable=False),
        sa.Column("question_source", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["practice_plans.id"]),
        sa.PrimaryKeyConstraint("plan_id", "sort_order"),
    )


def downgrade() -> None:
    op.drop_table("practice_plan_items")
    op.drop_index("ix_practice_plans_user_id", table_name="practice_plans")
    op.drop_table("practice_plans")
    op.drop_table("learner_label_stats")
    op.drop_index("ix_question_attempts_user_id", table_name="question_attempts")
    op.drop_index("ix_question_attempts_label", table_name="question_attempts")
    op.drop_table("question_attempts")
    op.drop_index("ix_study_sessions_user_id", table_name="study_sessions")
    op.drop_table("study_sessions")
    op.drop_index("ix_diagnostic_blueprints_level", table_name="diagnostic_blueprints")
    op.drop_table("diagnostic_blueprints")
    op.drop_index("ix_generated_questions_level", table_name="generated_questions")
    op.drop_index("ix_generated_questions_label", table_name="generated_questions")
    op.drop_table("generated_questions")
    op.drop_index("ix_question_bank_level", table_name="question_bank")
    op.drop_index("ix_question_bank_label", table_name="question_bank")
    op.drop_table("question_bank")
    op.drop_table("learner_profiles")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
