from pydantic import BaseModel


class CreatePlanRequest(BaseModel):
    target_count: int = 20


class PlanOut(BaseModel):
    plan_id: str
    target_count: int
    label_quota: dict
    questions: list[dict]
