"""Resume upload, AI parsing, deletion, and personalized interview service."""

import logging
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.ai.resume_analyzer import analyze_resume_text
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.resume import Resume
from app.models.user import User
from app.schemas.interview import InterviewCreateRequest, InterviewSessionResponse
from app.schemas.resume import ResumeQuestionRequest, ResumeSummary
from app.services import interview_service
from app.utils.file_validator import validate_and_save_pdf
from app.utils.pdf_parser import extract_text_from_pdf_bytes

logger = logging.getLogger(__name__)


async def upload_and_analyze_resume(db: Session, user: User, file: UploadFile) -> ResumeSummary:
    """Validate PDF, extract text safely, analyze with AI, and persist Resume record."""
    original_name, saved_path, pdf_bytes = await validate_and_save_pdf(file, subfolder=f"resumes/user_{user.id}")
    raw_text, _pages = extract_text_from_pdf_bytes(pdf_bytes)
    parsed = analyze_resume_text(raw_text)

    resume = Resume(
        user_id=user.id,
        file_name=original_name,
        file_path=str(saved_path),
        candidate_name=parsed.get("candidate_name"),
        extracted_skills=parsed.get("extracted_skills", []),
        education=parsed.get("education", []),
        projects=parsed.get("projects", []),
        experience=parsed.get("experience", []),
        raw_text=raw_text,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return ResumeSummary.model_validate(resume)


def list_user_resumes(db: Session, user_id: int) -> list[ResumeSummary]:
    """List all resumes uploaded by the authenticated user."""
    resumes = db.scalars(
        select(Resume)
        .where(Resume.user_id == user_id)
        .order_by(desc(Resume.created_at), desc(Resume.id))
    ).all()
    return [ResumeSummary.model_validate(r) for r in resumes]


def get_user_resume(db: Session, resume_id: int, user_id: int) -> ResumeSummary:
    """Fetch a single resume with strict ownership verification."""
    resume = db.scalar(select(Resume).where(Resume.id == resume_id))
    if not resume:
        raise NotFoundError("Resume not found.")
    if resume.user_id != user_id:
        raise ForbiddenError("You do not have access to this resume.")
    return ResumeSummary.model_validate(resume)


def delete_user_resume(db: Session, resume_id: int, user_id: int) -> None:
    """Delete a resume record owned by the user and remove its stored PDF safely."""
    resume = db.scalar(select(Resume).where(Resume.id == resume_id))
    if not resume:
        raise NotFoundError("Resume not found.")
    if resume.user_id != user_id:
        raise ForbiddenError("You do not have permission to delete this resume.")

    stored_path = Path(resume.file_path)
    db.delete(resume)
    db.commit()

    try:
        if stored_path.is_file():
            stored_path.unlink()
    except OSError as exc:
        logger.warning("Could not delete resume file '%s' from disk: %s", stored_path, exc)


def create_interview_from_resume(
    db: Session,
    resume_id: int,
    user: User,
    payload: ResumeQuestionRequest,
) -> InterviewSessionResponse:
    """Create a personalized mock interview session using an uploaded resume."""
    get_user_resume(db, resume_id, user.id)
    req = InterviewCreateRequest(
        job_role=payload.job_role,
        difficulty_level=payload.difficulty_level,
        interview_type=payload.interview_type,
        total_questions=payload.total_questions,
        resume_id=resume_id,
    )
    return interview_service.create_interview(db, user, req)
