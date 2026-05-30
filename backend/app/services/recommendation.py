from datetime import datetime, timedelta, timezone
import uuid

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
from app.services.ml_gateway import classify_wf_label, generate_question

WF_LABELS = ("prefix", "suffix", "compound_verb")


def _recency_factor(last_attempt_at: datetime | None) -> float:
    if not last_attempt_at:
        return 1.0
    if last_attempt_at.tzinfo is None:
        last_attempt_at = last_attempt_at.replace(tzinfo=timezone.utc)
    if last_attempt_at >= datetime.now(timezone.utc) - timedelta(days=7):
        return 1.0
    return 0.7


def build_quota(stats: list[LearnerLabelStat], target_count: int) -> dict[str, int]:
    scores = {}
    for label in WF_LABELS:
        stat = next((s for s in stats if s.label == label), None)
        if stat is None or stat.attempt_count == 0:
            scores[label] = 1.0
        else:
            scores[label] = max(0.01, stat.error_rate * _recency_factor(stat.last_attempt_at))
    total = sum(scores.values())
    quota = {label: round(target_count * scores[label] / total) for label in WF_LABELS}
    for label in WF_LABELS:
        if quota[label] == 0:
            quota[label] = 1
    return quota


def _seed_from_bank(db: Session) -> dict[str, str] | None:
    q = db.scalar(
        select(QuestionBank)
        .where(QuestionBank.is_active.is_(True))
        .order_by(func.random())
        .limit(1)
    )
    if not q:
        return None
    choices = [q.choice_0, q.choice_1, q.choice_2, q.choice_3]
    affix = choices[q.correct_index]
    return {"affix": affix, "root": affix[:1] if affix else affix, "word": affix}


def _bank_fallback(
    db: Session,
    level: str,
    used_ids: set,
) -> QuestionBank | None:
    stmt = (
        select(QuestionBank)
        .where(QuestionBank.is_active.is_(True), QuestionBank.level == level)
        .order_by(func.random())
        .limit(10)
    )
    for q in db.scalars(stmt).all():
        if q.id not in used_ids:
            used_ids.add(q.id)
            return q

    stmt = select(QuestionBank).where(QuestionBank.is_active.is_(True)).order_by(func.random()).limit(10)
    for q in db.scalars(stmt).all():
        if q.id not in used_ids:
            used_ids.add(q.id)
            return q
    return None


def create_practice_plan(db: Session, user_id: str, target_count: int, reason: str) -> PracticePlan:
    user_uuid = uuid.UUID(str(user_id))
    stats = db.scalars(select(LearnerLabelStat).where(LearnerLabelStat.user_id == user_uuid)).all()
    raw_quota = build_quota(stats, target_count)
    profile = db.get(LearnerProfile, user_uuid)
    level_for_plan = profile.target_level if profile else "N3"

    effective_quota = dict(raw_quota)

    order = 1
    used_bank_ids: set = set()
    planned_items: list[dict] = []
    for label, count in raw_quota.items():
        seed = _seed_from_bank(db)
        for _ in range(count):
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
                fallback = _bank_fallback(db, level_for_plan, used_bank_ids)
                if fallback:
                    planned_items.append(
                        {
                            "sort_order": order,
                            "label": label,
                            "question_source": "bank",
                            "question_id": fallback.id,
                        }
                    )
                    order += 1
                else:
                    effective_quota[label] = max(0, effective_quota[label] - 1)
                continue

            planned_items.append(
                {
                    "sort_order": order,
                    "label": label,
                    "question_source": "generated",
                    "generated": generated,
                    "predicted_label": predicted_label,
                }
            )
            order += 1

    plan = PracticePlan(
        user_id=user_uuid,
        reason=reason,
        target_count=sum(effective_quota.values()),
        label_quota=effective_quota,
    )
    db.add(plan)
    db.flush()

    for item in planned_items:
        if item["question_source"] == "bank":
            db.add(
                PracticePlanItem(
                    plan_id=plan.id,
                    sort_order=item["sort_order"],
                    question_id=item["question_id"],
                    label=item["label"],
                    question_source="bank",
                )
            )
            continue

        generated = item["generated"]
        gq = GeneratedQuestion(
            question_text=generated.question_text,
            choices=generated.choices,
            correct_index=generated.correct_index,
            label=item["predicted_label"],
            level=level_for_plan,
            validation_status="approved",
            triggered_by_plan_id=plan.id,
            target_label=item["label"],
            target_level=level_for_plan,
        )
        db.add(gq)
        db.flush()
        db.add(
            PracticePlanItem(
                plan_id=plan.id,
                sort_order=item["sort_order"],
                generated_qid=gq.id,
                label=item["label"],
                question_source="generated",
            )
        )

    plan.label_quota = effective_quota
    return plan
