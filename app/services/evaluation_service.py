"""Answer evaluation business logic service."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.answer_evaluator import evaluate_answer
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.interview import EvaluationResult, Interview, InterviewQuestion, UserAnswer
from app.schemas.evaluation import (
    EvaluationDetail,
    InterviewEvaluationsResponse,
    QuestionEvaluationItem,
)


def evaluate_user_answer(db: Session, question: InterviewQuestion, answer: UserAnswer) -> EvaluationResult:
    """Run AI evaluation on a submitted UserAnswer and persist EvaluationResult."""
    result = evaluate_answer(
        question_text=question.question_text,
        topic=question.topic,
        question_type=question.question_type,
        expected_answer=question.expected_answer,
        evaluation_criteria=list(question.evaluation_criteria or []),
        user_answer=answer.answer_text,
    )

    existing = db.scalar(select(EvaluationResult).where(EvaluationResult.answer_id == answer.id))
    if existing:
        existing.score = result["score"]
        existing.positive_feedback = result["positive_feedback"]
        existing.missing_points = result["missing_points"]
        existing.correct_explanation = result["correct_explanation"]
        existing.improved_answer = result["improved_answer"]
        existing.rubric_breakdown = result["rubric_breakdown"]
        db.add(existing)
        return existing

    evaluation = EvaluationResult(
        answer_id=answer.id,
        score=result["score"],
        positive_feedback=result["positive_feedback"],
        missing_points=result["missing_points"],
        correct_explanation=result["correct_explanation"],
        improved_answer=result["improved_answer"],
        rubric_breakdown=result["rubric_breakdown"],
    )
    db.add(evaluation)
    return evaluation


def build_question_evaluation_items(interview: Interview) -> list[QuestionEvaluationItem]:
    """Map an interview's questions, answers, and evaluations into response items."""
    items: list[QuestionEvaluationItem] = []
    for q in interview.questions:
        ans = q.answer
        eval_obj = ans.evaluation if ans else None
        items.append(
            QuestionEvaluationItem(
                question_id=q.id,
                question_order=q.question_order,
                question_text=q.question_text,
                topic=q.topic,
                question_type=q.question_type,
                expected_answer=q.expected_answer,
                user_answer=ans.answer_text if ans else None,
                time_spent_seconds=ans.time_spent_seconds if ans else 0,
                evaluation=EvaluationDetail.model_validate(eval_obj) if eval_obj else None,
            )
        )
    return items


def get_interview_evaluations(db: Session, interview_id: int, user_id: int) -> InterviewEvaluationsResponse:
    """Return all question-wise evaluations for an owned interview."""
    interview = db.scalar(
        select(Interview)
        .options(
            selectinload(Interview.questions)
            .selectinload(InterviewQuestion.answer)
            .selectinload(UserAnswer.evaluation)
        )
        .where(Interview.id == interview_id)
    )
    if not interview:
        raise NotFoundError("Interview session not found.")
    if interview.user_id != user_id:
        raise ForbiddenError("You do not have access to these evaluations.")

    return InterviewEvaluationsResponse(
        interview_id=interview.id,
        job_role=interview.job_role,
        difficulty_level=interview.difficulty_level,
        interview_type=interview.interview_type,
        status=interview.status,
        items=build_question_evaluation_items(interview),
    )
