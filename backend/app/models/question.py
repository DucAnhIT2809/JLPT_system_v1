import uuid
from datetime import datetime

from sqlalchemy import JSON, Uuid, Boolean, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class QuestionBank(Base):
    __tablename__ = "question_bank"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    question_text: Mapped[str] = mapped_column(Text)
    choice_0: Mapped[str] = mapped_column(String(100))
    choice_1: Mapped[str] = mapped_column(String(100))
    choice_2: Mapped[str] = mapped_column(String(100))
    choice_3: Mapped[str] = mapped_column(String(100))
    correct_index: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(20), index=True)
    level: Mapped[str] = mapped_column(String(2), index=True, default="N3")
    difficulty_score: Mapped[float] = mapped_column(Float, default=0.5)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DiagnosticBlueprint(Base):
    __tablename__ = "diagnostic_blueprints"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    level: Mapped[str] = mapped_column(String(2), index=True)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    sort_order: Mapped[int] = mapped_column(Integer)


class GeneratedQuestion(Base):
    __tablename__ = "generated_questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    question_text: Mapped[str] = mapped_column(Text)
    choices: Mapped[list[str]] = mapped_column(JSON)
    correct_index: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(20), index=True)
    level: Mapped[str] = mapped_column(String(2), index=True)
    difficulty_score: Mapped[float] = mapped_column(Float, default=0.5)
    triggered_by_plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    target_label: Mapped[str | None] = mapped_column(String(20), nullable=True)
    target_level: Mapped[str | None] = mapped_column(String(2), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
