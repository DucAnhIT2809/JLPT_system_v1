import uuid
from dataclasses import dataclass

from sqlalchemy import String, cast, select
from sqlalchemy.orm import Session

from app.models import QuestionBank


@dataclass(frozen=True)
class QuestionSnapshot:
    id: uuid.UUID
    correct_index: int
    label: str
    question_text: str
    choices: tuple[str, str, str, str]


def get_question_by_id(db: Session, question_id: uuid.UUID | str) -> QuestionBank | None:
    """Load QuestionBank — SQLite lưu UUID dạng text nên luôn tra bằng cast."""
    qid = str(uuid.UUID(str(question_id)))
    return db.scalar(select(QuestionBank).where(cast(QuestionBank.id, String) == qid))


def snapshot_question(q: QuestionBank) -> QuestionSnapshot:
    """Đọc field trước commit / trước khi session expire."""
    return QuestionSnapshot(
        id=q.id,
        correct_index=int(q.correct_index),
        label=str(q.label),
        question_text=str(q.question_text),
        choices=(q.choice_0, q.choice_1, q.choice_2, q.choice_3),
    )


def load_question_snapshot(db: Session, question_id: uuid.UUID | str) -> QuestionSnapshot | None:
    q = get_question_by_id(db, question_id)
    if q is None:
        return None
    return snapshot_question(q)
