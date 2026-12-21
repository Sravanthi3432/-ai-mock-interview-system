"""Interview, question, answer, and dashboard Pydantic schemas."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

JobRoleLiteral = Literal[
    "Python Developer",
    "Java Developer",
    "SQL Developer",
    "Frontend Developer",
    "Backend Developer",
    "Full Stack Developer",
]

DifficultyLiteral = Literal["Beginner", "Intermediate", "Advanced"]

InterviewTypeLiteral = Literal[
    "Technical Interview",
    "HR Interview",
    "Coding Interview",
    "Mixed Interview",
]


class InterviewCreateRequest(BaseModel):
    job_role: JobRoleLiteral
    difficulty_level: DifficultyLiteral
    interview_type: InterviewTypeLiteral
    total_questions: int = Field(default=5, ge=1, le=15)
    resume_id: Optional[int] = None


class SavedAnswerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_id: int
    answer_text: str
    time_spent_seconds: int
    submitted_at: datetime
    updated_at: datetime


class InterviewQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_order: int
    question_text: str
    topic: str
    question_type: str
    saved_answer: Optional[SavedAnswerSummary] = None


class InterviewSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_role: str
    difficulty_level: str
    interview_type: str
    total_questions: int
    status: str
    duration_seconds: int
    resume_id: Optional[int] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    questions: list[InterviewQuestionResponse]


class InterviewListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_role: str
    difficulty_level: str
    interview_type: str
    total_questions: int
    answered_count: int
    status: str
    duration_seconds: int
    average_score: Optional[float] = None
    performance_percentage: Optional[float] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


class AnswerSaveRequest(BaseModel):
    question_id: int
    answer_text: str = Field(..., max_length=15000)
    time_spent_seconds: int = Field(default=0, ge=0, le=36000)
    session_duration_seconds: Optional[int] = Field(default=None, ge=0, le=72000)


class AnswerSaveResponse(BaseModel):
    answer_id: int
    question_id: int
    interview_id: int
    answer_text: str
    time_spent_seconds: int
    evaluated: bool = False
    score: Optional[float] = None
    message: str


class DashboardTrendPoint(BaseModel):
    interview_id: int
    label: str
    job_role: str
    average_score: float
    performance_percentage: float
    date: datetime


class DashboardSummaryResponse(BaseModel):
    user_name: str
    target_role: Optional[str] = None
    total_interviews: int
    completed_interviews: int
    average_score: float
    best_score: float
    total_resumes: int
    recent_interviews: list[InterviewListItem]
    score_trend: list[DashboardTrendPoint]
