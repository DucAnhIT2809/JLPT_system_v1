import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import GeneratedQuestion, LearnerLabelStat, QuestionAttempt
from app.services.ml_gateway import classify_wf_label, normalize_question_text
from app.services.questions import load_question_snapshot

WF_LABELS = ("prefix", "suffix", "compound_verb")


def _effective_attempt_label(attempt: QuestionAttempt) -> str | None:
    label = attempt.predicted_label or attempt.label
    return label if label in WF_LABELS else None


def classify_attempts_for_session(db: Session, session_id: uuid.UUID | str) -> None:
    """Fill classifier labels for all attempts in a session.

    Bank questions are classified from `(question_text, correct_answer)`.
    Generated questions already carry the requested label; we persist that as
    the predicted label so the learner profile has one uniform field to read.
    """
    sid = uuid.UUID(str(session_id))
    attempts = db.scalars(select(QuestionAttempt).where(QuestionAttempt.session_id == sid)).all()
    for attempt in attempts:
        if _effective_attempt_label(attempt):
            continue

        predicted_label: str | None = None
        confidence: float | None = None

        if attempt.generated_qid:
            generated = db.get(GeneratedQuestion, attempt.generated_qid)
            if generated:
                predicted_label = generated.label
                confidence = 1.0
        elif attempt.question_id:
            snap = load_question_snapshot(db, attempt.question_id)
            if snap:
                correct_answer = snap.choices[snap.correct_index]
                predicted_label, confidence = classify_wf_label(
                    normalize_question_text(snap.question_text),
                    correct_answer,
                )

        if predicted_label in WF_LABELS:
            attempt.predicted_label = predicted_label
            attempt.label_confidence = confidence
            # Keep the legacy `label` column aligned for old endpoints/rows.
            attempt.label = predicted_label


def recompute_label_stats(db: Session, user_id: str) -> None:
    user_uuid = uuid.UUID(str(user_id))
    for label in WF_LABELS:
        rows = db.scalars(
            select(QuestionAttempt).where(QuestionAttempt.user_id == user_uuid)
        ).all()
        label_rows = [r for r in rows if _effective_attempt_label(r) == label]
        attempt_count = len(label_rows)
        correct_count = sum(1 for r in label_rows if r.is_correct)
        error_rate = 0.0 if attempt_count == 0 else 1 - (correct_count / attempt_count)
        last_attempt = max((r.answered_at for r in label_rows), default=None)

        stat = db.get(LearnerLabelStat, {"user_id": user_uuid, "label": label})
        if stat is None:
            stat = LearnerLabelStat(user_id=user_uuid, label=label)
            db.add(stat)

        stat.attempt_count = attempt_count
        stat.correct_count = correct_count
        stat.error_rate = float(error_rate)
        stat.last_attempt_at = last_attempt
