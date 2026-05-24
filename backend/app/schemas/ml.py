from pydantic import BaseModel


class ClassifyRequest(BaseModel):
    question_text: str
    answer: str | None = None


class ClassifyResponse(BaseModel):
    label: str
    confidence: float


class GenerateRequest(BaseModel):
    target_label: str
    target_level: str


class GenerateResponse(BaseModel):
    question_text: str
    choices: list[str]
    correct_index: int
    predicted_label: str
    confidence: float
