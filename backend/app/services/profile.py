from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LearnerLabelStat, QuestionAttempt

WF_LABELS = ("prefix", "suffix", "compound_verb")


def recompute_label_stats(db: Session, user_id: str) -> None:
    for label in WF_LABELS:
        rows = db.scalars(
            select(QuestionAttempt).where(
                QuestionAttempt.user_id == user_id, QuestionAttempt.label == label
            )
        ).all()
        attempt_count = len(rows)
        correct_count = sum(1 for r in rows if r.is_correct)
        error_rate = 0.0 if attempt_count == 0 else 1 - (correct_count / attempt_count)
        last_attempt = max((r.answered_at for r in rows), default=None)

        stat = db.get(LearnerLabelStat, {"user_id": user_id, "label": label})
        if stat is None:
            stat = LearnerLabelStat(user_id=user_id, label=label)
            db.add(stat)

        stat.attempt_count = attempt_count
        stat.correct_count = correct_count
        stat.error_rate = float(error_rate)
        stat.last_attempt_at = last_attempt or datetime.now(timezone.utc)
