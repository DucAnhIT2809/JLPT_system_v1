import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import QuestionBank, User
from app.routers.deps import get_current_user
from app.services.ml_gateway import classify_wf_label, normalize_question_text
from app.services.questions import get_question_by_id

router = APIRouter(prefix="/admin", tags=["admin"])


def _ensure_admin(current_user: User) -> None:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")


def _is_wf_question(question: str, answers: list[str]) -> bool:
    if "（" not in question and "(" not in question and "_" not in question:
        return False
    if len(answers) != 4:
        return False
    short_choices = sum(1 for a in answers if len(a.strip()) <= 5)
    return short_choices >= 3


@router.post("/questions/import")
async def import_questions(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _ensure_admin(current_user)
    content = await file.read()
    import json

    data = json.loads(content.decode("utf-8"))
    imported = skipped = flagged = 0
    for row in data:
        answers = row.get("answers") or []
        if not _is_wf_question(row.get("question", ""), answers):
            skipped += 1
            continue
        correct_idx = int(row.get("correctAnswer", 0))
        correct_answer = answers[correct_idx] if 0 <= correct_idx < len(answers) else answers[0]
        label, confidence = classify_wf_label(row.get("question", ""), correct_answer)
        q = QuestionBank(
            question_text=normalize_question_text(row.get("question", "")),
            choice_0=answers[0],
            choice_1=answers[1],
            choice_2=answers[2],
            choice_3=answers[3],
            correct_index=int(row.get("correctAnswer", 0)),
            label=label,
            level=row.get("level", "N3"),
            source=row.get("source"),
            is_active=confidence >= 0.7,
        )
        if confidence < 0.7:
            flagged += 1
        db.add(q)
        imported += 1
    db.commit()
    return {"imported": imported, "skipped": skipped, "flagged": flagged}


@router.get("/questions")
def list_questions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    _ensure_admin(current_user)
    qs = db.scalars(select(QuestionBank).order_by(QuestionBank.created_at.desc())).all()
    return [{"id": str(q.id), "label": q.label, "level": q.level, "active": q.is_active} for q in qs]


@router.patch("/questions/{question_id}")
def patch_question(
    question_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _ensure_admin(current_user)
    q = get_question_by_id(db, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    if "is_active" in payload:
        q.is_active = bool(payload["is_active"])
    db.commit()
    return {"message": "ok"}


@router.get("/stats")
def stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    _ensure_admin(current_user)
    total = len(db.scalars(select(QuestionBank)).all())
    active = len(db.scalars(select(QuestionBank).where(QuestionBank.is_active.is_(True))).all())
    return {"total_questions": total, "active_questions": active}
