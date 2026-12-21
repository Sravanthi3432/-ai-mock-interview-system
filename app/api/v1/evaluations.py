"""Answer evaluation API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.evaluation import InterviewEvaluationsResponse
from app.services import evaluation_service

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


@router.get("/interview/{interview_id}", response_model=InterviewEvaluationsResponse)
def get_evaluations_for_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewEvaluationsResponse:
    """Return question-wise AI evaluation results for an interview."""
    return evaluation_service.get_interview_evaluations(db, interview_id, current_user.id)
