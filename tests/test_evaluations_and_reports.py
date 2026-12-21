"""Tests for AI answer evaluation, strict grading, and performance report generation."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_strict_grading_and_report_generation(client: TestClient):
    auth = register_and_login(client, email="eval@example.com")
    headers = auth["headers"]

    create_resp = client.post(
        "/api/v1/interviews",
        headers=headers,
        json={
            "job_role": "Python Developer",
            "difficulty_level": "Intermediate",
            "interview_type": "Technical Interview",
            "total_questions": 2,
        },
    )
    assert create_resp.status_code == 201
    iv = create_resp.json()
    q1 = iv["questions"][0]
    q2 = iv["questions"][1]

    # Q1: Strong, accurate technical answer about lists/tuples/sets
    client.post(
        f"/api/v1/interviews/{iv['id']}/answers",
        headers=headers,
        json={
            "question_id": q1["id"],
            "answer_text": (
                "In Python, lists are mutable ordered sequences with O(n) membership lookup, "
                "tuples are immutable ordered sequences that are hashable when their elements are hashable "
                "and can serve as dictionary keys, while sets are mutable unordered collections of unique "
                "hashable items offering O(1) average lookup time complexity."
            ),
            "time_spent_seconds": 75,
        },
    )

    # Q2: Irrelevant / non-answer should receive a low score
    client.post(
        f"/api/v1/interviews/{iv['id']}/answers",
        headers=headers,
        json={
            "question_id": q2["id"],
            "answer_text": "banana pizza hello world",
            "time_spent_seconds": 10,
        },
    )

    complete_resp = client.post(
        f"/api/v1/interviews/{iv['id']}/complete",
        headers=headers,
        json={"duration_seconds": 120},
    )
    assert complete_resp.status_code == 200
    report = complete_resp.json()
    assert report["total_questions"] == 2
    assert report["answered_questions"] == 2
    assert report["correct_answers"] == 1

    items = report["question_evaluations"]
    q1_score = items[0]["evaluation"]["score"]
    q2_score = items[1]["evaluation"]["score"]
    assert q1_score >= 6.5
    assert q2_score <= 2.5

    # Verify saved report & evaluations endpoints
    fetched_report = client.get(f"/api/v1/reports/interview/{iv['id']}", headers=headers)
    assert fetched_report.status_code == 200
    assert fetched_report.json()["average_score"] == report["average_score"]

    fetched_evals = client.get(f"/api/v1/evaluations/interview/{iv['id']}", headers=headers)
    assert fetched_evals.status_code == 200
    assert len(fetched_evals.json()["items"]) == 2

    list_reports = client.get("/api/v1/reports", headers=headers)
    assert list_reports.status_code == 200
    assert len(list_reports.json()) == 1


def test_report_access_forbidden_for_other_user(client: TestClient):
    owner = register_and_login(client, email="owner@example.com")
    other = register_and_login(client, email="other@example.com")

    iv = client.post(
        "/api/v1/interviews",
        headers=owner["headers"],
        json={
            "job_role": "Java Developer",
            "difficulty_level": "Beginner",
            "interview_type": "Technical Interview",
            "total_questions": 2,
        },
    ).json()
    client.post(f"/api/v1/interviews/{iv['id']}/complete", headers=owner["headers"], json={"duration_seconds": 30})

    forbidden_rep = client.get(f"/api/v1/reports/interview/{iv['id']}", headers=other["headers"])
    assert forbidden_rep.status_code == 403

    forbidden_eval = client.get(f"/api/v1/evaluations/interview/{iv['id']}", headers=other["headers"])
    assert forbidden_eval.status_code == 403
