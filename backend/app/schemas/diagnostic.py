from pydantic import BaseModel


class AnswerRequest(BaseModel):
    question_id: str
    selected_index: int
    response_time_ms: int | None = None


class SessionStartOut(BaseModel):
    session_id: str
    total_questions: int
    questions: list[dict]


class SessionAnswerOut(BaseModel):
    is_correct: bool
    correct_index: int
    label: str
    explanation: str


class SessionResultOut(BaseModel):
    session_id: str
    total_questions: int
    correct_count: int
    stats: dict
    plan_id: str | None = None
