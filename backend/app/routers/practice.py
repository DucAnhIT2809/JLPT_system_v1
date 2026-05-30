import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    GeneratedQuestion,
    PracticePlan,
    PracticePlanItem,
    QuestionAttempt,
    QuestionBank,
    StudySession,
    User,
)
from app.routers.deps import get_current_user
from app.schemas.diagnostic import AnswerRequest
from app.schemas.practice import CreatePlanRequest, PlanOut
from app.services.profile import classify_attempts_for_session, recompute_label_stats
from app.services.ml_gateway import normalize_question_text
from app.services.questions import get_question_by_id, load_question_snapshot, snapshot_question
from app.services.recommendation import create_practice_plan

router = APIRouter(prefix="/practice", tags=["practice"])


@router.post("/plan")
def create_plan(
    payload: CreatePlanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    plan = create_practice_plan(db, str(current_user.id), payload.target_count, "post_practice")
    db.commit()
    return {"plan_id": str(plan.id)}


@router.get("/plans")
def list_plans(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    plans = db.scalars(
        select(PracticePlan).where(PracticePlan.user_id == current_user.id).order_by(PracticePlan.created_at.desc())
    ).all()
    return [
        {
            "id": str(p.id),
            "created_at": p.created_at,
            "target_count": p.target_count,
            "label_quota": p.label_quota,
            "is_completed": p.is_completed,
        }
        for p in plans
    ]


@router.get("/plan/{plan_id}", response_model=PlanOut)
def get_plan(plan_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PlanOut:
    plan = db.get(PracticePlan, uuid.UUID(plan_id))
    if not plan or plan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plan not found")
    if plan.is_completed:
        raise HTTPException(status_code=400, detail="Practice plan already completed")
    items = db.scalars(
        select(PracticePlanItem)
        .where(PracticePlanItem.plan_id == plan.id)
        .order_by(PracticePlanItem.sort_order.asc())
    ).all()
    questions = []
    for item in items:
        if item.question_source == "bank" and item.question_id:
            q = get_question_by_id(db, item.question_id) if item.question_id else None
            if q:
                snap = snapshot_question(q)
                questions.append(
                    {
                        "id": str(snap.id),
                        "source": "bank",
                        "question_text": normalize_question_text(snap.question_text),
                        "choices": list(snap.choices),
                        "label": snap.label,
                    }
                )
        elif item.generated_qid:
            gq = db.get(GeneratedQuestion, item.generated_qid)
            if gq:
                questions.append(
                    {
                        "id": str(gq.id),
                        "source": "generated",
                        "question_text": gq.question_text,
                        "choices": gq.choices,
                        "label": gq.label,
                    }
                )
    return PlanOut(
        plan_id=str(plan.id),
        target_count=plan.target_count,
        label_quota=plan.label_quota,
        questions=questions,
    )


@router.post("/{plan_id}/answer")
def answer(
    plan_id: str,
    payload: AnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    plan = db.get(PracticePlan, uuid.UUID(plan_id))
    if not plan or plan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plan not found")

    question_id = uuid.UUID(payload.question_id)
    snap = load_question_snapshot(db, question_id)
    gq = None
    if snap is None:
        gq = db.get(GeneratedQuestion, question_id)
        if not gq:
            raise HTTPException(status_code=404, detail="Question not found")

    session = db.scalar(
        select(StudySession)
        .where(StudySession.user_id == current_user.id, StudySession.session_type == "practice", StudySession.finished_at.is_(None))
        .order_by(StudySession.started_at.desc())
    )
    if session is None:
        session = StudySession(user_id=current_user.id, session_type="practice")
        db.add(session)
        db.flush()

    if snap:
        correct_index = snap.correct_index
        label = "unclassified"
        bank_qid = snap.id
        gen_qid = None
        predicted_label = None
        label_confidence = None
    else:
        correct_index = int(gq.correct_index)
        label = str(gq.label)
        bank_qid = None
        gen_qid = gq.id
        predicted_label = label
        label_confidence = 1.0

    is_correct = payload.selected_index == correct_index
    attempt_stmt = select(QuestionAttempt).where(QuestionAttempt.session_id == session.id)
    if bank_qid:
        attempt_stmt = attempt_stmt.where(QuestionAttempt.question_id == bank_qid)
    else:
        attempt_stmt = attempt_stmt.where(QuestionAttempt.generated_qid == gen_qid)

    attempt = db.scalar(attempt_stmt)
    if attempt is None:
        attempt = QuestionAttempt(
            session_id=session.id,
            user_id=current_user.id,
        )
        db.add(attempt)

    attempt.question_id = bank_qid
    attempt.generated_qid = gen_qid
    attempt.selected_index = payload.selected_index
    attempt.is_correct = is_correct
    attempt.label = label
    attempt.predicted_label = predicted_label
    attempt.label_confidence = label_confidence
    attempt.response_time_ms = payload.response_time_ms
    db.commit()
    return {
        "is_correct": is_correct,
        "correct_index": correct_index,
        "label": predicted_label or "pending",
    }


@router.post("/{plan_id}/finish")
def finish(plan_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    plan = db.get(PracticePlan, uuid.UUID(plan_id))
    if not plan or plan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plan not found")
    session = db.scalar(
        select(StudySession)
        .where(StudySession.user_id == current_user.id, StudySession.session_type == "practice", StudySession.finished_at.is_(None))
        .order_by(StudySession.started_at.desc())
    )
    if not session:
        raise HTTPException(status_code=400, detail="No active practice session")
    attempts = db.scalars(select(QuestionAttempt).where(QuestionAttempt.session_id == session.id)).all()
    session.total_questions = len(attempts)
    session.correct_count = sum(1 for a in attempts if a.is_correct)
    session.finished_at = datetime.now(timezone.utc)
    plan.is_completed = True

    classify_attempts_for_session(db, session.id)
    recompute_label_stats(db, str(current_user.id))
    db.commit()
    return {"message": "ok", "next_plan_id": None}


@router.get("/{plan_id}/result")
def result(plan_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    plan = db.get(PracticePlan, uuid.UUID(plan_id))
    if not plan or plan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plan not found")
    latest_session = db.scalar(
        select(StudySession)
        .where(StudySession.user_id == current_user.id, StudySession.session_type == "practice")
        .order_by(StudySession.started_at.desc())
    )
    return {
        "plan_id": str(plan.id),
        "completed": plan.is_completed,
        "score": {
            "correct_count": latest_session.correct_count if latest_session else 0,
            "total_questions": latest_session.total_questions if latest_session else 0,
        },
    }
