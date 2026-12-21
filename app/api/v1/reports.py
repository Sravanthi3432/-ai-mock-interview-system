"""Performance report and interview comparison API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.report import PerformanceReportDetailResponse, PerformanceReportSummary
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Performance Reports"])


@router.get("", response_model=list[PerformanceReportSummary])
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PerformanceReportSummary]:
    """List all saved performance reports for comparison across interviews."""
    return report_service.list_user_reports(db, current_user.id)


@router.get("/interview/{interview_id}", response_model=PerformanceReportDetailResponse)
def get_interview_report(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PerformanceReportDetailResponse:
    """Retrieve the detailed performance report for a completed interview."""
    return report_service.get_report_by_interview(db, interview_id, current_user.id)
