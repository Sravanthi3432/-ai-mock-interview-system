"""Resume upload, listing, deletion, and personalized question generation routes."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.interview import InterviewSessionResponse
from app.schemas.resume import ResumeQuestionRequest, ResumeSummary
from app.services import resume_service

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeSummary, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeSummary:
    """Upload a PDF resume, extract structured sections with AI, and store it."""
    return await resume_service.upload_and_analyze_resume(db, current_user, file)


@router.get("", response_model=list[ResumeSummary])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ResumeSummary]:
    """List all resumes uploaded by the authenticated user."""
    return resume_service.list_user_resumes(db, current_user.id)


@router.get("/{resume_id}", response_model=ResumeSummary)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeSummary:
    """Get parsed details of a specific uploaded resume."""
    return resume_service.get_user_resume(db, resume_id, current_user.id)


@router.delete("/{resume_id}", response_model=MessageResponse)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an uploaded resume owned by the user."""
    resume_service.delete_user_resume(db, resume_id, current_user.id)
    return MessageResponse(message="Resume deleted successfully.")


@router.post("/{resume_id}/generate-questions", response_model=InterviewSessionResponse, status_code=status.HTTP_201_CREATED)
def generate_interview_from_resume(
    resume_id: int,
    payload: ResumeQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionResponse:
    """Launch a personalized mock interview tailored to the uploaded resume."""
    return resume_service.create_interview_from_resume(db, resume_id, current_user, payload)
