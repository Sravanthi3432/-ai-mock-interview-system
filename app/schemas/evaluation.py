"""Answer evaluation Pydantic schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class EvaluationDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    score: float
    positive_feedback: str
    missing_points: list[str]
    correct_explanation: str
    improved_answer: str
    rubric_breakdown: dict[str, float]
    evaluated_at: datetime


class QuestionEvaluationItem(BaseModel):
    question_id: int
    question_order: int
    question_text: str
    topic: str
    question_type: str
    expected_answer: str
    user_answer: Optional[str] = None
    time_spent_seconds: int = 0
    evaluation: Optional[EvaluationDetail] = None


class InterviewEvaluationsResponse(BaseModel):
    interview_id: int
    job_role: str
    difficulty_level: str
    interview_type: str
    status: str
    items: list[QuestionEvaluationItem]
