from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LearnerLabelStat, LearnerProfile, LearnerVocabGap, StudySession, User
from app.routers.deps import get_current_user
from app.schemas.profile import LabelStatOut, ProfileOut, UpdateProfileRequest

router = APIRouter(tags=["profile"])


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ProfileOut:
    profile = db.get(LearnerProfile, current_user.id)
    stats = db.scalars(select(LearnerLabelStat).where(LearnerLabelStat.user_id == current_user.id)).all()
    return ProfileOut(
        user_id=str(current_user.id),
        target_level=profile.target_level if profile else "N3",
        onboarding_done=profile.onboarding_done if profile else False,
        exam_date=profile.exam_date if profile else None,
        stats=[
            LabelStatOut(
                label=s.label,
                attempt_count=s.attempt_count,
                correct_count=s.correct_count,
                error_rate=s.error_rate,
            )
            for s in stats
        ],
    )


@router.patch("/me/profile", response_model=ProfileOut)
def patch_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = db.get(LearnerProfile, current_user.id)
    if profile is None:
        profile = LearnerProfile(user_id=current_user.id, target_level="N3")
        db.add(profile)
        db.flush()
    if payload.target_level:
        profile.target_level = payload.target_level
    if payload.exam_date is not None:
        profile.exam_date = payload.exam_date
    db.commit()
    return get_profile(current_user, db)


@router.get("/me/weakness")
def weakness(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    stats = db.scalars(select(LearnerLabelStat).where(LearnerLabelStat.user_id == current_user.id)).all()
    return {
        "labels": [
            {
                "label": s.label,
                "error_rate": s.error_rate,
                "attempt_count": s.attempt_count,
            }
            for s in stats
        ],
        "vocab_gaps": [
            {"word": g.word, "jlpt_level": g.jlpt_level, "note": g.note}
            for g in db.scalars(
                select(LearnerVocabGap).where(LearnerVocabGap.user_id == current_user.id).limit(20)
            ).all()
        ],
    }


@router.get("/me/history")
def history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    sessions = db.scalars(
        select(StudySession)
        .where(StudySession.user_id == current_user.id, StudySession.finished_at.is_not(None))
        .order_by(StudySession.started_at.desc())
    ).all()
    return [
        {
            "id": str(s.id),
            "type": s.session_type,
            "total_questions": s.total_questions,
            "correct_count": s.correct_count,
            "started_at": s.started_at,
            "finished_at": s.finished_at,
        }
        for s in sessions
    ]
