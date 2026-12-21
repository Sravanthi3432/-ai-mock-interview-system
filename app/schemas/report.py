"""Performance report Pydantic schemas."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evaluation import QuestionEvaluationItem


class InterviewCompleteRequest(BaseModel):
    duration_seconds: int = Field(default=0, ge=0, le=72000)


class PerformanceReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    job_role: str
    difficulty_level: str
    interview_type: str
    duration_seconds: int
    total_questions: int
    answered_questions: int
    correct_answers: int
    average_score: float
    performance_percentage: float
    strong_topics: list[str]
    weak_topics: list[str]
    improvement_suggestions: list[str]
    generated_at: datetime


class PerformanceReportDetailResponse(PerformanceReportSummary):
    question_evaluations: list[QuestionEvaluationItem]
