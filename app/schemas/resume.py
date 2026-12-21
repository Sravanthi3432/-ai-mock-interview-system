"""Resume upload and personalized interview generation schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.interview import DifficultyLiteral, InterviewTypeLiteral, JobRoleLiteral


class ResumeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    candidate_name: Optional[str] = None
    extracted_skills: list[str]
    education: list[str]
    projects: list[str]
    experience: list[str]
    created_at: datetime


class ResumeQuestionRequest(BaseModel):
    job_role: JobRoleLiteral = "Full Stack Developer"
    difficulty_level: DifficultyLiteral = "Intermediate"
    interview_type: InterviewTypeLiteral = "Technical Interview"
    total_questions: int = Field(default=5, ge=1, le=10)
