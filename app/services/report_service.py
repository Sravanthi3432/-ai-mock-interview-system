"""Performance report generation and interview history comparison service."""

from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.interview import Interview, InterviewQuestion, UserAnswer
from app.models.report import InterviewReport
from app.models.user import User
from app.schemas.report import PerformanceReportDetailResponse, PerformanceReportSummary
from app.services.evaluation_service import build_question_evaluation_items, evaluate_user_answer

CORRECT_SCORE_THRESHOLD = 6.0


def complete_interview_and_generate_report(
    db: Session,
    interview_id: int,
    user: User,
    duration_seconds: int = 0,
) -> PerformanceReportDetailResponse:
    """Evaluate all submitted answers, mark interview completed, and persist PerformanceReport."""
    interview = db.scalar(
        select(Interview)
        .options(
            selectinload(Interview.questions)
            .selectinload(InterviewQuestion.answer)
            .selectinload(UserAnswer.evaluation),
            selectinload(Interview.report),
        )
        .where(Interview.id == interview_id)
    )
    if not interview:
        raise NotFoundError("Interview session not found.")
    if interview.user_id != user.id:
        raise ForbiddenError("You do not have permission to complete this interview.")

    # Evaluate every submitted answer that does not yet have an evaluation
    for q in interview.questions:
        if q.answer and q.answer.answer_text.strip():
            if not q.answer.evaluation:
                evaluate_user_answer(db, q, q.answer)

    db.flush()
    db.refresh(interview)

    # Re-query with fresh relationships for report aggregation
    interview = db.scalar(
        select(Interview)
        .options(
            selectinload(Interview.questions)
            .selectinload(InterviewQuestion.answer)
            .selectinload(UserAnswer.evaluation),
            selectinload(Interview.report),
        )
        .where(Interview.id == interview_id)
    )

    total_questions = len(interview.questions)
    answered_questions = 0
    correct_answers = 0
    total_score = 0.0
    topic_scores: dict[str, list[float]] = defaultdict(list)

    for q in interview.questions:
        if q.answer and q.answer.answer_text.strip() and q.answer.evaluation:
            answered_questions += 1
            score = float(q.answer.evaluation.score)
            total_score += score
            if score >= CORRECT_SCORE_THRESHOLD:
                correct_answers += 1
            topic_scores[q.topic].append(score)
        else:
            topic_scores[q.topic].append(0.0)

    average_score = round(total_score / max(1, total_questions), 2)
    performance_percentage = round((average_score / 10.0) * 100.0, 1)

    strong_topics: list[str] = []
    weak_topics: list[str] = []
    for topic, scores in topic_scores.items():
        topic_avg = sum(scores) / len(scores)
        if topic_avg >= 7.0:
            strong_topics.append(topic)
        elif topic_avg < CORRECT_SCORE_THRESHOLD:
            weak_topics.append(topic)

    suggestions: list[str] = []
    if answered_questions < total_questions:
        unanswered = total_questions - answered_questions
        suggestions.append(
            f"You left {unanswered} question(s) unanswered. Practice pacing with the interview timer to attempt every question."
        )
    if weak_topics:
        suggestions.append(
            f"Prioritize reviewing: {', '.join(weak_topics[:4])}. Use the RAG Prep Chatbot to drill core definitions and examples."
        )
    if strong_topics:
        suggestions.append(
            f"Strong performance in {', '.join(strong_topics[:3])}. Keep reinforcing these with deeper edge-case scenarios."
        )
    if not suggestions:
        suggestions.append("Consistent mid-range performance. Focus on adding concrete trade-offs and code/SQL examples to reach 8+/10.")

    interview.status = "completed"
    interview.duration_seconds = max(interview.duration_seconds, duration_seconds)
    if not interview.completed_at:
        interview.completed_at = datetime.now(timezone.utc)

    report = interview.report
    if report:
        report.total_questions = total_questions
        report.answered_questions = answered_questions
        report.correct_answers = correct_answers
        report.average_score = average_score
        report.performance_percentage = performance_percentage
        report.strong_topics = strong_topics
        report.weak_topics = weak_topics
        report.improvement_suggestions = suggestions
        report.generated_at = datetime.now(timezone.utc)
    else:
        report = InterviewReport(
            interview_id=interview.id,
            user_id=user.id,
            total_questions=total_questions,
            answered_questions=answered_questions,
            correct_answers=correct_answers,
            average_score=average_score,
            performance_percentage=performance_percentage,
            strong_topics=strong_topics,
            weak_topics=weak_topics,
            improvement_suggestions=suggestions,
        )
        db.add(report)

    db.commit()
    db.refresh(report)

    return _to_detail_response(interview, report)


def get_report_by_interview(db: Session, interview_id: int, user_id: int) -> PerformanceReportDetailResponse:
    """Fetch a saved PerformanceReport along with question-wise evaluations."""
    interview = db.scalar(
        select(Interview)
        .options(
            selectinload(Interview.questions)
            .selectinload(InterviewQuestion.answer)
            .selectinload(UserAnswer.evaluation),
            selectinload(Interview.report),
        )
        .where(Interview.id == interview_id)
    )
    if not interview:
        raise NotFoundError("Interview session not found.")
    if interview.user_id != user_id:
        raise ForbiddenError("You do not have access to this performance report.")
    if not interview.report:
        raise NotFoundError("Performance report has not been generated yet. Complete the interview first.")

    return _to_detail_response(interview, interview.report)


def list_user_reports(db: Session, user_id: int) -> list[PerformanceReportSummary]:
    """List all performance reports owned by the user for history & comparison."""
    reports = db.scalars(
        select(InterviewReport)
        .options(selectinload(InterviewReport.interview))
        .where(InterviewReport.user_id == user_id)
        .order_by(desc(InterviewReport.generated_at), desc(InterviewReport.id))
    ).all()

    summaries: list[PerformanceReportSummary] = []
    for rep in reports:
        iv = rep.interview
        summaries.append(
            PerformanceReportSummary(
                id=rep.id,
                interview_id=rep.interview_id,
                job_role=iv.job_role if iv else "Mock Interview",
                difficulty_level=iv.difficulty_level if iv else "Intermediate",
                interview_type=iv.interview_type if iv else "Technical Interview",
                duration_seconds=iv.duration_seconds if iv else 0,
                total_questions=rep.total_questions,
                answered_questions=rep.answered_questions,
                correct_answers=rep.correct_answers,
                average_score=rep.average_score,
                performance_percentage=rep.performance_percentage,
                strong_topics=list(rep.strong_topics or []),
                weak_topics=list(rep.weak_topics or []),
                improvement_suggestions=list(rep.improvement_suggestions or []),
                generated_at=rep.generated_at,
            )
        )
    return summaries


def _to_detail_response(interview: Interview, report: InterviewReport) -> PerformanceReportDetailResponse:
    return PerformanceReportDetailResponse(
        id=report.id,
        interview_id=interview.id,
        job_role=interview.job_role,
        difficulty_level=interview.difficulty_level,
        interview_type=interview.interview_type,
        duration_seconds=interview.duration_seconds,
        total_questions=report.total_questions,
        answered_questions=report.answered_questions,
        correct_answers=report.correct_answers,
        average_score=report.average_score,
        performance_percentage=report.performance_percentage,
        strong_topics=list(report.strong_topics or []),
        weak_topics=list(report.weak_topics or []),
        improvement_suggestions=list(report.improvement_suggestions or []),
        generated_at=report.generated_at,
        question_evaluations=build_question_evaluation_items(interview),
    )
