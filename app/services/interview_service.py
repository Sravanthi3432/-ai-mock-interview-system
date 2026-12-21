"""Interview session and answer submission business logic."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.ai.question_generator import generate_interview_questions
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.interview import Interview, InterviewQuestion, UserAnswer
from app.models.resume import Resume
from app.models.user import User
from app.schemas.interview import (
    AnswerSaveRequest,
    AnswerSaveResponse,
    InterviewCreateRequest,
    InterviewListItem,
    InterviewQuestionResponse,
    InterviewSessionResponse,
    SavedAnswerSummary,
)


def _get_owned_interview(db: Session, interview_id: int, user_id: int) -> Interview:
    interview = db.scalar(
        select(Interview)
        .options(
            selectinload(Interview.questions).selectinload(InterviewQuestion.answer).selectinload(UserAnswer.evaluation),
            selectinload(Interview.report),
        )
        .where(Interview.id == interview_id)
    )
    if not interview:
        raise NotFoundError("Interview session not found.")
    if interview.user_id != user_id:
        raise ForbiddenError("You do not have access to this interview session.")
    return interview


def create_interview(db: Session, user: User, payload: InterviewCreateRequest) -> InterviewSessionResponse:
    """Create a new mock interview and generate non-repeating AI questions."""
    resume_context: Optional[dict] = None
    if payload.resume_id is not None:
        resume = db.scalar(select(Resume).where(Resume.id == payload.resume_id))
        if not resume or resume.user_id != user.id:
            raise NotFoundError("Selected resume was not found.")
        resume_context = {
            "candidate_name": resume.candidate_name,
            "extracted_skills": resume.extracted_skills,
            "projects": resume.projects,
            "experience": resume.experience,
        }

    recent_q_rows = db.scalars(
        select(InterviewQuestion.question_text)
        .join(Interview, InterviewQuestion.interview_id == Interview.id)
        .where(Interview.user_id == user.id, Interview.job_role == payload.job_role)
        .order_by(desc(InterviewQuestion.id))
        .limit(25)
    ).all()

    generated = generate_interview_questions(
        job_role=payload.job_role,
        difficulty_level=payload.difficulty_level,
        interview_type=payload.interview_type,
        total_questions=payload.total_questions,
        avoid_questions=list(recent_q_rows),
        resume_context=resume_context,
    )

    interview = Interview(
        user_id=user.id,
        resume_id=payload.resume_id,
        job_role=payload.job_role,
        difficulty_level=payload.difficulty_level,
        interview_type=payload.interview_type,
        total_questions=len(generated),
        status="in_progress",
    )
    db.add(interview)
    db.flush()

    for idx, q in enumerate(generated, start=1):
        db.add(
            InterviewQuestion(
                interview_id=interview.id,
                question_order=idx,
                question_text=q["question_text"],
                topic=q["topic"],
                question_type=q["question_type"],
                expected_answer=q["expected_answer"],
                evaluation_criteria=q.get("evaluation_criteria", []),
            )
        )

    db.commit()
    return get_interview_session(db, interview.id, user.id)


def get_interview_session(db: Session, interview_id: int, user_id: int) -> InterviewSessionResponse:
    """Return full interview details, ordered questions, and any saved answers."""
    interview = _get_owned_interview(db, interview_id, user_id)
    questions = [
        InterviewQuestionResponse(
            id=q.id,
            question_order=q.question_order,
            question_text=q.question_text,
            topic=q.topic,
            question_type=q.question_type,
            saved_answer=SavedAnswerSummary.model_validate(q.answer) if q.answer else None,
        )
        for q in interview.questions
    ]
    return InterviewSessionResponse(
        id=interview.id,
        job_role=interview.job_role,
        difficulty_level=interview.difficulty_level,
        interview_type=interview.interview_type,
        total_questions=interview.total_questions,
        status=interview.status,
        duration_seconds=interview.duration_seconds,
        resume_id=interview.resume_id,
        started_at=interview.started_at,
        completed_at=interview.completed_at,
        questions=questions,
    )


def list_user_interviews(
    db: Session,
    user_id: int,
    job_role: Optional[str] = None,
    status_filter: Optional[str] = None,
) -> list[InterviewListItem]:
    """List all interviews owned by the user, newest first."""
    stmt = (
        select(Interview)
        .options(selectinload(Interview.answers), selectinload(Interview.report))
        .where(Interview.user_id == user_id)
        .order_by(desc(Interview.started_at), desc(Interview.id))
    )
    if job_role:
        stmt = stmt.where(Interview.job_role == job_role)
    if status_filter:
        stmt = stmt.where(Interview.status == status_filter)

    interviews = db.scalars(stmt).all()
    items: list[InterviewListItem] = []
    for iv in interviews:
        items.append(
            InterviewListItem(
                id=iv.id,
                job_role=iv.job_role,
                difficulty_level=iv.difficulty_level,
                interview_type=iv.interview_type,
                total_questions=iv.total_questions,
                answered_count=len(iv.answers),
                status=iv.status,
                duration_seconds=iv.duration_seconds,
                average_score=iv.report.average_score if iv.report else None,
                performance_percentage=iv.report.performance_percentage if iv.report else None,
                started_at=iv.started_at,
                completed_at=iv.completed_at,
            )
        )
    return items


def save_user_answer(
    db: Session,
    interview_id: int,
    user: User,
    payload: AnswerSaveRequest,
) -> AnswerSaveResponse:
    """Create, update, or clear the user's answer for a question in an active interview."""
    interview = _get_owned_interview(db, interview_id, user.id)
    if interview.status == "completed":
        raise ValidationError("This interview is already completed and cannot be modified.")

    question = next((q for q in interview.questions if q.id == payload.question_id), None)
    if not question:
        raise NotFoundError("Question does not belong to this interview session.")

    if payload.session_duration_seconds is not None:
        interview.duration_seconds = max(interview.duration_seconds, payload.session_duration_seconds)

    cleaned_answer = payload.answer_text.strip()
    existing = db.scalar(select(UserAnswer).where(UserAnswer.question_id == question.id))

    if not cleaned_answer:
        if existing:
            db.delete(existing)
        db.commit()
        return AnswerSaveResponse(
            answer_id=0,
            question_id=question.id,
            interview_id=interview.id,
            answer_text="",
            time_spent_seconds=0,
            evaluated=False,
            score=None,
            message="Answer cleared.",
        )

    if existing:
        existing.answer_text = cleaned_answer
        existing.time_spent_seconds = payload.time_spent_seconds
        existing.updated_at = datetime.now(timezone.utc)
        answer = existing
    else:
        answer = UserAnswer(
            question_id=question.id,
            interview_id=interview.id,
            user_id=user.id,
            answer_text=cleaned_answer,
            time_spent_seconds=payload.time_spent_seconds,
        )
        db.add(answer)

    db.commit()
    db.refresh(answer)

    return AnswerSaveResponse(
        answer_id=answer.id,
        question_id=question.id,
        interview_id=interview.id,
        answer_text=answer.answer_text,
        time_spent_seconds=answer.time_spent_seconds,
        evaluated=answer.evaluation is not None,
        score=answer.evaluation.score if answer.evaluation else None,
        message="Answer saved successfully.",
    )


def delete_interview(db: Session, interview_id: int, user_id: int) -> None:
    """Delete an interview session owned by the user (cascades questions, answers, report)."""
    interview = _get_owned_interview(db, interview_id, user_id)
    db.delete(interview)
    db.commit()
