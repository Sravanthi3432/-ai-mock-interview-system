"""Interview configuration, session retrieval, answer saving, and deletion routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.interview import (
    AnswerSaveRequest,
    AnswerSaveResponse,
    InterviewCreateRequest,
    InterviewListItem,
    InterviewSessionResponse,
)
from app.schemas.report import InterviewCompleteRequest, PerformanceReportDetailResponse
from app.services import interview_service, report_service

router = APIRouter(prefix="/interviews", tags=["Interviews"])


@router.post("", response_model=InterviewSessionResponse, status_code=status.HTTP_201_CREATED)
def create_interview(
    payload: InterviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionResponse:
    """Create a configured mock interview and generate AI questions."""
    return interview_service.create_interview(db, current_user, payload)


@router.get("", response_model=list[InterviewListItem])
def list_interviews(
    job_role: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InterviewListItem]:
    """List the authenticated user's mock interviews."""
    return interview_service.list_user_interviews(
        db, current_user.id, job_role=job_role, status_filter=status_filter
    )


@router.get("/{interview_id}", response_model=InterviewSessionResponse)
def get_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionResponse:
    """Retrieve a single interview session with questions and saved answers."""
    return interview_service.get_interview_session(db, interview_id, current_user.id)


@router.delete("/{interview_id}", response_model=MessageResponse)
def delete_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an interview session owned by the user."""
    interview_service.delete_interview(db, interview_id, current_user.id)
    return MessageResponse(message="Interview deleted successfully.")


@router.post("/{interview_id}/answers", response_model=AnswerSaveResponse)
def save_answer(
    interview_id: int,
    payload: AnswerSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnswerSaveResponse:
    """Save, update, or clear the user's answer for a question during an active interview."""
    return interview_service.save_user_answer(db, interview_id, current_user, payload)


@router.post("/{interview_id}/complete", response_model=PerformanceReportDetailResponse)
def complete_interview(
    interview_id: int,
    payload: InterviewCompleteRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PerformanceReportDetailResponse:
    """Complete the interview, evaluate all answers via AI, and persist the performance report."""
    duration = payload.duration_seconds if payload else 0
    return report_service.complete_interview_and_generate_report(db, interview_id, current_user, duration)
