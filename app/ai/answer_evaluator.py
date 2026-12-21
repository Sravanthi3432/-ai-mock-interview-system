"""Strict AI answer evaluation via Google Gemini with deterministic dev fallback."""

import logging
import re
from typing import Any

from app.ai.gemini_client import gemini_client

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "and", "or",
    "in", "on", "for", "with", "as", "by", "at", "from", "that", "this", "it",
    "you", "we", "they", "can", "will", "how", "what", "when", "why", "which",
}


def evaluate_answer(
    question_text: str,
    topic: str,
    question_type: str,
    expected_answer: str,
    evaluation_criteria: list[str],
    user_answer: str,
) -> dict[str, Any]:
    """Evaluate a candidate's answer strictly across 5 rubric dimensions."""
    cleaned = (user_answer or "").strip()
    if not cleaned:
        return _empty_answer_result(expected_answer, evaluation_criteria)

    if not gemini_client.is_mock_mode:
        try:
            return _evaluate_with_gemini(
                question_text=question_text,
                topic=topic,
                question_type=question_type,
                expected_answer=expected_answer,
                evaluation_criteria=evaluation_criteria,
                user_answer=cleaned,
            )
        except Exception as exc:
            logger.warning("Gemini answer evaluation failed (%s); falling back to local rubric evaluator.", exc)

    return _evaluate_mock(
        question_text=question_text,
        expected_answer=expected_answer,
        evaluation_criteria=evaluation_criteria,
        user_answer=cleaned,
    )


def _empty_answer_result(expected_answer: str, criteria: list[str]) -> dict[str, Any]:
    return {
        "score": 0.0,
        "positive_feedback": "No answer was submitted for this question.",
        "missing_points": criteria or ["Provide a direct technical explanation addressing the question."],
        "correct_explanation": expected_answer,
        "improved_answer": expected_answer,
        "rubric_breakdown": {
            "technical_correctness": 0.0,
            "relevance": 0.0,
            "conceptual_understanding": 0.0,
            "completeness": 0.0,
            "clarity": 0.0,
        },
    }


def _evaluate_with_gemini(
    question_text: str,
    topic: str,
    question_type: str,
    expected_answer: str,
    evaluation_criteria: list[str],
    user_answer: str,
) -> dict[str, Any]:
    criteria_text = "\n".join(f"- {c}" for c in evaluation_criteria) or "- Core accuracy and clarity"
    prompt = f"""You are a strict, fair senior technical interviewer grading a candidate's response.

Question ({question_type} | Topic: {topic}):
{question_text}

Reference Expected Answer:
{expected_answer}

Key Evaluation Criteria:
{criteria_text}

Candidate's Answer:
\"\"\"{user_answer}\"\"\"

GRADING RULES (STRICT):
1. Do NOT give high scores to vague, off-topic, irrelevant, meme/gibberish, or technically incorrect answers. An irrelevant or wrong answer MUST score between 0.0 and 2.5 out of 10.
2. Partially correct answers with missing key concepts should score 3.5 to 6.5.
3. Accurate, well-structured, complete answers covering the criteria should score 7.0 to 10.0.
4. Score each of the 5 rubric dimensions from 0.0 to 10.0.

Return ONLY valid JSON with these exact keys:
- "score": number (0.0 to 10.0, rounded to 1 decimal)
- "rubric_breakdown": object with numeric keys "technical_correctness", "relevance", "conceptual_understanding", "completeness", "clarity" (each 0.0 to 10.0)
- "positive_feedback": string (what was good, or honest note if weak/irrelevant)
- "missing_points": array of strings (specific missed concepts or mistakes)
- "correct_explanation": string (concise, accurate explanation of the right answer)
- "improved_answer": string (a model interview-ready response)
"""
    raw = gemini_client.generate_json(prompt, temperature=0.2)
    score = round(min(10.0, max(0.0, float(raw.get("score", 0.0)))), 1)
    rubric_raw = raw.get("rubric_breakdown") or {}
    rubric = {
        key: round(min(10.0, max(0.0, float(rubric_raw.get(key, score)))), 1)
        for key in (
            "technical_correctness",
            "relevance",
            "conceptual_understanding",
            "completeness",
            "clarity",
        )
    }
    return {
        "score": score,
        "positive_feedback": str(raw.get("positive_feedback", "Evaluation completed.")).strip(),
        "missing_points": [str(p) for p in (raw.get("missing_points") or [])][:6],
        "correct_explanation": str(raw.get("correct_explanation", expected_answer)).strip(),
        "improved_answer": str(raw.get("improved_answer", expected_answer)).strip(),
        "rubric_breakdown": rubric,
    }


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9_+#]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def _evaluate_mock(
    question_text: str,
    expected_answer: str,
    evaluation_criteria: list[str],
    user_answer: str,
) -> dict[str, Any]:
    """Deterministic keyword, relevance, and completeness evaluator for dev/test mode."""
    ans_tokens = _tokenize(user_answer)
    ref_tokens = _tokenize(f"{question_text} {expected_answer} {' '.join(evaluation_criteria)}")

    word_count = len(user_answer.split())
    overlap = ans_tokens & ref_tokens
    overlap_ratio = len(overlap) / max(1, min(len(ref_tokens), 18))

    # Strict penalty for irrelevant / too-short / non-matching answers
    if word_count < 4 or len(overlap) == 0:
        score = 1.5 if word_count >= 4 else 1.0
        return {
            "score": score,
            "positive_feedback": "Your response was recorded, but it does not address the core technical requirements of the question.",
            "missing_points": evaluation_criteria or ["Directly answer the technical question with relevant concepts."],
            "correct_explanation": expected_answer,
            "improved_answer": f"A strong response would explain: {expected_answer}",
            "rubric_breakdown": {
                "technical_correctness": score,
                "relevance": 1.0,
                "conceptual_understanding": score,
                "completeness": 1.0,
                "clarity": 2.0 if word_count >= 4 else 1.0,
            },
        }

    length_factor = min(1.0, word_count / 32.0)
    raw_score = 2.5 + (overlap_ratio * 5.2) + (length_factor * 2.3)
    score = round(min(9.5, max(2.0, raw_score)), 1)

    matched_criteria = []
    missing_criteria = []
    for criterion in evaluation_criteria:
        c_tokens = _tokenize(criterion)
        if c_tokens and len(c_tokens & ans_tokens) > 0:
            matched_criteria.append(criterion)
        else:
            missing_criteria.append(criterion)

    if not missing_criteria and score < 7.5:
        missing_criteria.append("Include a brief real-world example or edge-case consideration.")

    positive = (
        f"Good coverage of {', '.join(matched_criteria[:2])}."
        if matched_criteria
        else "Shows partial familiarity with the topic terminology."
    )

    rubric = {
        "technical_correctness": round(min(10.0, score + 0.2), 1),
        "relevance": round(min(10.0, 3.0 + overlap_ratio * 7.0), 1),
        "conceptual_understanding": score,
        "completeness": round(max(1.5, score - (0.6 if missing_criteria else 0.0)), 1),
        "clarity": round(min(10.0, 4.0 + length_factor * 5.5), 1),
    }

    return {
        "score": score,
        "positive_feedback": positive,
        "missing_points": missing_criteria[:5],
        "correct_explanation": expected_answer,
        "improved_answer": expected_answer,
        "rubric_breakdown": rubric,
    }
