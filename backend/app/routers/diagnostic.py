import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    DiagnosticBlueprint,
    LearnerProfile,
    PracticePlan,
    QuestionAttempt,
    QuestionBank,
    StudySession,
    User,
)
from app.routers.deps import get_current_user
from app.schemas.diagnostic import AnswerRequest, SessionAnswerOut, SessionResultOut, SessionStartOut
from app.services.ml_gateway import normalize_question_text
from app.services.profile import recompute_label_stats
from app.services.questions import load_question_snapshot, snapshot_question
from app.services.recommendation import create_practice_plan

router = APIRouter(prefix="/diagnostic", tags=["diagnostic"])

WF_LABELS = ("prefix", "suffix", "compound_verb")
TARGET_DIAGNOSTIC_COUNT = 21


def _question_to_item(q: QuestionBank) -> dict:
    snap = snapshot_question(q)
    return {
        "id": str(snap.id),
        "question_text": normalize_question_text(snap.question_text),
        "choices": list(snap.choices),
        "label": snap.label,
    }


def _stratified_pick(db: Session, level: str | None, per_label: int = 7) -> list[QuestionBank]:
    questions: list[QuestionBank] = []
    for label in WF_LABELS:
        stmt = select(QuestionBank).where(
            QuestionBank.is_active.is_(True),
            QuestionBank.label == label,
        )
        if level:
            stmt = stmt.where(QuestionBank.level == level)
        picked = db.scalars(stmt.order_by(func.random()).limit(per_label)).all()
        questions.extend(picked)
    return questions


def _load_diagnostic_questions(db: Session, level: str) -> list[QuestionBank]:
    blueprint_rows = db.scalars(
        select(DiagnosticBlueprint)
        .where(DiagnosticBlueprint.level == level)
        .order_by(DiagnosticBlueprint.sort_order.asc())
    ).all()
    if blueprint_rows:
        question_ids = [r.question_id for r in blueprint_rows]
        found = db.scalars(
            select(QuestionBank).where(
                QuestionBank.id.in_(question_ids),
                QuestionBank.is_active.is_(True),
            )
        ).all()
        by_id = {q.id: q for q in found}
        ordered = [by_id[qid] for qid in question_ids if qid in by_id]
        if len(ordered) >= TARGET_DIAGNOSTIC_COUNT:
            return ordered[:TARGET_DIAGNOSTIC_COUNT]

    questions = _stratified_pick(db, level)
    if len(questions) < TARGET_DIAGNOSTIC_COUNT:
        # Ngân hàng có thể chỉ có một level (vd. toàn N3) — lấy thêm không lọc level
        extra = _stratified_pick(db, None)
        seen = {q.id for q in questions}
        for q in extra:
            if q.id not in seen:
                questions.append(q)
                seen.add(q.id)
            if len(questions) >= TARGET_DIAGNOSTIC_COUNT:
                break
    return questions[:TARGET_DIAGNOSTIC_COUNT]


@router.post("/start", response_model=SessionStartOut)
def start(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> SessionStartOut:
    profile = db.get(LearnerProfile, current_user.id)
    level = profile.target_level if profile else "N3"
    questions = _load_diagnostic_questions(db, level)
    if not questions:
        raise HTTPException(
            status_code=400,
            detail="Ngân hàng câu hỏi đang trống. Vui lòng import dữ liệu trước.",
        )

    # Serialize trước commit — tránh ObjectDeletedError khi session expire
    question_items = [_question_to_item(q) for q in questions]

    session = StudySession(
        user_id=current_user.id,
        session_type="diagnostic",
        total_questions=len(question_items),
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return SessionStartOut(
        session_id=str(session.id),
        total_questions=len(question_items),
        questions=question_items,
    )


@router.post("/{session_id}/answer", response_model=SessionAnswerOut)
def answer(
    session_id: str,
    payload: AnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionAnswerOut:
    sess = db.get(StudySession, uuid.UUID(session_id))
    if not sess or sess.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")
    snap = load_question_snapshot(db, payload.question_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi")
    is_correct = payload.selected_index == snap.correct_index
    db.add(
        QuestionAttempt(
            session_id=sess.id,
            user_id=current_user.id,
            question_id=snap.id,
            selected_index=payload.selected_index,
            is_correct=is_correct,
            label=snap.label,
            response_time_ms=payload.response_time_ms,
        )
    )
    db.commit()
    return SessionAnswerOut(
        is_correct=is_correct,
        correct_index=snap.correct_index,
        label=snap.label,
        explanation=f"Nhóm câu hỏi: {snap.label}. Đáp án đúng là lựa chọn {snap.correct_index + 1}.",
    )


@router.post("/{session_id}/finish")
def finish(session_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    sess = db.get(StudySession, uuid.UUID(session_id))
    if not sess or sess.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")
    attempts = db.scalars(select(QuestionAttempt).where(QuestionAttempt.session_id == sess.id)).all()
    sess.correct_count = sum(1 for a in attempts if a.is_correct)
    sess.total_questions = len(attempts)
    sess.finished_at = datetime.now(timezone.utc)

    recompute_label_stats(db, str(current_user.id))
    plan = create_practice_plan(db, str(current_user.id), target_count=20, reason="post_diagnostic")

    profile = db.get(LearnerProfile, current_user.id)
    if profile:
        profile.onboarding_done = True
    db.commit()
    return {"message": "ok", "plan_id": str(plan.id)}


@router.get("/{session_id}/result", response_model=SessionResultOut)
def result(session_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> SessionResultOut:
    sess = db.get(StudySession, uuid.UUID(session_id))
    if not sess or sess.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")
    attempts_all = db.scalars(select(QuestionAttempt).where(QuestionAttempt.session_id == sess.id)).all()
    stats = {}
    labels = {a.label for a in attempts_all}
    for label in labels:
        attempts = [a for a in attempts_all if a.label == label]
        correct = sum(1 for a in attempts if a.is_correct)
        stats[label] = {
            "attempt_count": len(attempts),
            "error_rate": 0 if len(attempts) == 0 else 1 - (correct / len(attempts)),
        }
    latest_plan = db.scalar(
        select(PracticePlan)
        .where(PracticePlan.user_id == current_user.id)
        .order_by(PracticePlan.created_at.desc())
    )
    return SessionResultOut(
        session_id=str(sess.id),
        total_questions=sess.total_questions,
        correct_count=sess.correct_count,
        stats=stats,
        plan_id=str(latest_plan.id) if latest_plan else None,
    )
