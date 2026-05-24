from fastapi import APIRouter, Header, HTTPException

from app.core.config import settings
from app.schemas.ml import ClassifyRequest, ClassifyResponse, GenerateRequest, GenerateResponse
from app.services.ml_gateway import classify_wf_label, generate_question

router = APIRouter(prefix="/ml", tags=["ml"])


def _check_internal_token(x_internal_token: str | None) -> None:
    if x_internal_token != settings.ml_internal_token:
        raise HTTPException(status_code=403, detail="Forbidden")


@router.post("/classify", response_model=ClassifyResponse)
def classify(payload: ClassifyRequest, x_internal_token: str | None = Header(default=None)) -> ClassifyResponse:
    _check_internal_token(x_internal_token)
    label, confidence = classify_wf_label(payload.question_text, payload.answer)
    return ClassifyResponse(label=label, confidence=confidence)


@router.post("/generate", response_model=GenerateResponse)
def generate(payload: GenerateRequest, x_internal_token: str | None = Header(default=None)) -> GenerateResponse:
    _check_internal_token(x_internal_token)
    return generate_question(payload.target_label, payload.target_level)
