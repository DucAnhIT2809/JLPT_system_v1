from datetime import date

from pydantic import BaseModel


class UpdateProfileRequest(BaseModel):
    target_level: str | None = None
    exam_date: date | None = None


class LabelStatOut(BaseModel):
    label: str
    attempt_count: int
    correct_count: int
    error_rate: float


class ProfileOut(BaseModel):
    user_id: str
    target_level: str
    onboarding_done: bool
    exam_date: date | None
    stats: list[LabelStatOut]
