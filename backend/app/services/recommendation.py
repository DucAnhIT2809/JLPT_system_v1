from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    GeneratedQuestion,
    LearnerLabelStat,
    LearnerProfile,
    PracticePlan,
    PracticePlanItem,
    QuestionBank,
)
from app.services.ml_gateway import classify_wf_label, generate_question, generation_seed

WF_LABELS = ("prefix", "suffix", "compound_verb")


def _recency_factor(last_attempt_at: datetime | None) -> float:
    if not last_attempt_at:
        return 1.0
    if last_attempt_at >= datetime.now(timezone.utc) - timedelta(days=7):
        return 1.0
    return 0.7


def build_quota(stats: list[LearnerLabelStat], target_count: int) -> dict[str, int]:
    scores = {}
    for label in WF_LABELS:
        stat = next((s for s in stats if s.label == label), None)
        if stat is None:
            scores[label] = 1.0
        else:
            scores[label] = max(0.01, stat.error_rate * _recency_factor(stat.last_attempt_at))
    total = sum(scores.values())
    quota = {label: round(target_count * scores[label] / total) for label in WF_LABELS}
    for label in WF_LABELS:
        if quota[label] == 0:
            quota[label] = 1
    return quota


def _seed_from_bank(db: Session, label: str) -> dict[str, str] | None:
    q = db.scalar(
        select(QuestionBank)
        .where(QuestionBank.label == label, QuestionBank.is_active.is_(True))
        .order_by(func.random())
        .limit(1)
    )
    if not q:
        return None
    choices = [q.choice_0, q.choice_1, q.choice_2, q.choice_3]
    affix = choices[q.correct_index]
    return generation_seed(label, affix=affix, root=affix[:1] if affix else affix, word=affix)


def create_practice_plan(db: Session, user_id: str, target_count: int, reason: str) -> PracticePlan:
    stats = db.scalars(select(LearnerLabelStat).where(LearnerLabelStat.user_id == user_id)).all()
    raw_quota = build_quota(stats, target_count)
    profile = db.get(LearnerProfile, user_id)
    level_for_plan = profile.target_level if profile else "N3"

    effective_quota = dict(raw_quota)

    plan = PracticePlan(
        user_id=user_id,
        reason=reason,
        target_count=target_count,
        label_quota=effective_quota,
    )
    db.add(plan)
    db.flush()

    order = 1
    for label, count in raw_quota.items():
        questions = db.scalars(
            select(QuestionBank)
            .where(QuestionBank.label == label, QuestionBank.is_active.is_(True))
            .order_by(
                QuestionBank.difficulty_score.asc()
                if any(s.label == label and s.error_rate > 0.6 for s in stats)
                else func.random()
            )
            .limit(count)
        ).all()
        for q in questions:
            db.add(
                PracticePlanItem(
                    plan_id=plan.id,
                    sort_order=order,
                    question_id=q.id,
                    label=label,
                    question_source="bank",
                )
            )
            order += 1

        missing = count - len(questions)
        seed = _seed_from_bank(db, label)
        for _ in range(max(0, missing)):
            generated = generate_question(
                label,
                level_for_plan,
                word=seed["word"] if seed else None,
                affix=seed["affix"] if seed else None,
                root=seed["root"] if seed else None,
            )
            correct_answer = generated.choices[generated.correct_index]
            predicted_label, confidence = classify_wf_label(generated.question_text, correct_answer)
            if predicted_label != label or confidence < 0.8:
                effective_quota[label] = max(0, effective_quota[label] - 1)
                continue
            gq = GeneratedQuestion(
                question_text=generated.question_text,
                choices=generated.choices,
                correct_index=generated.correct_index,
                label=predicted_label,
                level=level_for_plan,
                validation_status="approved",
                triggered_by_plan_id=plan.id,
                target_label=label,
                target_level=level_for_plan,
            )
            db.add(gq)
            db.flush()
            db.add(
                PracticePlanItem(
                    plan_id=plan.id,
                    sort_order=order,
                    generated_qid=gq.id,
                    label=label,
                    question_source="generated",
                )
            )
            order += 1
    plan.label_quota = effective_quota
    plan.target_count = sum(effective_quota.values())
    return plan
