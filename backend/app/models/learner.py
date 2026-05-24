import uuid
from datetime import datetime

from sqlalchemy import JSON, Uuid, Boolean, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class LearnerLabelStat(Base):
    __tablename__ = "learner_label_stats"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id"), primary_key=True
    )
    label: Mapped[str] = mapped_column(String(20), primary_key=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    error_rate: Mapped[float] = mapped_column(Float, default=0.0)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PracticePlan(Base):
    __tablename__ = "practice_plans"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reason: Mapped[str] = mapped_column(String(30))
    target_count: Mapped[int] = mapped_column(Integer, default=20)
    label_quota: Mapped[dict] = mapped_column(JSON)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)


class LearnerVocabGap(Base):
    __tablename__ = "learner_vocab_gaps"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), primary_key=True)
    word: Mapped[str] = mapped_column(String(100), primary_key=True)
    jlpt_level: Mapped[str] = mapped_column(String(2), default="N3")
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PracticePlanItem(Base):
    __tablename__ = "practice_plan_items"

    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("practice_plans.id"), primary_key=True
    )
    sort_order: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    generated_qid: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    label: Mapped[str] = mapped_column(String(20))
    question_source: Mapped[str] = mapped_column(String(20), default="bank")
