"""Dashboard aggregation service."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.report import InterviewReport
from app.models.resume import Resume
from app.models.user import User, UserProfile
from app.schemas.interview import DashboardSummaryResponse, DashboardTrendPoint
from app.services.interview_service import list_user_interviews


def get_dashboard_summary(db: Session, user: User) -> DashboardSummaryResponse:
    """Compute dashboard KPIs, score trend, and recent interview history for the user."""
    all_interviews = list_user_interviews(db, user.id)
    completed = [iv for iv in all_interviews if iv.status == "completed"]

    reports = db.scalars(
        select(InterviewReport)
        .where(InterviewReport.user_id == user.id)
        .order_by(InterviewReport.generated_at.asc())
    ).all()

    avg_score = 0.0
    best_score = 0.0
    if reports:
        scores = [float(r.average_score) for r in reports]
        avg_score = round(sum(scores) / len(scores), 2)
        best_score = round(max(scores), 2)

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    total_resumes = db.scalar(select(func.count(Resume.id)).where(Resume.user_id == user.id)) or 0

    interview_map = {iv.id: iv for iv in all_interviews}
    trend_points: list[DashboardTrendPoint] = []
    for idx, rep in enumerate(reports[-10:], start=1):
        iv = interview_map.get(rep.interview_id)
        role_label = iv.job_role if iv else "Mock Interview"
        trend_points.append(
            DashboardTrendPoint(
                interview_id=rep.interview_id,
                label=f"#{idx} {role_label.split()[0]}",
                job_role=role_label,
                average_score=round(float(rep.average_score), 2),
                performance_percentage=round(float(rep.performance_percentage), 1),
                date=rep.generated_at,
            )
        )

    return DashboardSummaryResponse(
        user_name=user.full_name,
        target_role=profile.target_role if profile else None,
        total_interviews=len(all_interviews),
        completed_interviews=len(completed),
        average_score=avg_score,
        best_score=best_score,
        total_resumes=int(total_resumes),
        recent_interviews=all_interviews[:5],
        score_trend=trend_points,
    )
