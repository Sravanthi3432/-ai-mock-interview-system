"""Tests for interview creation, non-repeating questions, answer saving, and dashboard."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_create_interview_and_avoid_repeat_questions(client: TestClient):
    auth = register_and_login(client, email="iv1@example.com")
    headers = auth["headers"]

    resp1 = client.post(
        "/api/v1/interviews",
        headers=headers,
        json={
            "job_role": "Python Developer",
            "difficulty_level": "Intermediate",
            "interview_type": "Technical Interview",
            "total_questions": 3,
        },
    )
    assert resp1.status_code == 201
    iv1 = resp1.json()
    assert len(iv1["questions"]) == 3
    q_texts_1 = {q["question_text"] for q in iv1["questions"]}

    # Second interview for same role should avoid duplicating questions from the first
    resp2 = client.post(
        "/api/v1/interviews",
        headers=headers,
        json={
            "job_role": "Python Developer",
            "difficulty_level": "Intermediate",
            "interview_type": "Technical Interview",
            "total_questions": 2,
        },
    )
    assert resp2.status_code == 201
    iv2 = resp2.json()
    q_texts_2 = {q["question_text"] for q in iv2["questions"]}
    assert q_texts_1.isdisjoint(q_texts_2)


def test_save_and_update_answer_and_ownership_isolation(client: TestClient):
    user_a = register_and_login(client, email="usera@example.com")
    user_b = register_and_login(client, email="userb@example.com")

    create_resp = client.post(
        "/api/v1/interviews",
        headers=user_a["headers"],
        json={
            "job_role": "SQL Developer",
            "difficulty_level": "Beginner",
            "interview_type": "Mixed Interview",
            "total_questions": 3,
        },
    )
    assert create_resp.status_code == 201
    iv = create_resp.json()
    q1_id = iv["questions"][0]["id"]

    # Save answer
    ans_resp = client.post(
        f"/api/v1/interviews/{iv['id']}/answers",
        headers=user_a["headers"],
        json={
            "question_id": q1_id,
            "answer_text": "WHERE filters rows before GROUP BY while HAVING filters groups after aggregation.",
            "time_spent_seconds": 45,
            "session_duration_seconds": 50,
        },
    )
    assert ans_resp.status_code == 200
    assert ans_resp.json()["question_id"] == q1_id

    # Update same answer
    upd_resp = client.post(
        f"/api/v1/interviews/{iv['id']}/answers",
        headers=user_a["headers"],
        json={
            "question_id": q1_id,
            "answer_text": "Updated answer: WHERE filters individual rows prior to GROUP BY; HAVING filters grouped rows.",
            "time_spent_seconds": 60,
        },
    )
    assert upd_resp.status_code == 200
    assert "Updated answer" in upd_resp.json()["answer_text"]

    # User B must not access User A's interview
    forbidden_resp = client.get(f"/api/v1/interviews/{iv['id']}", headers=user_b["headers"])
    assert forbidden_resp.status_code == 403


def test_dashboard_summary_counts(client: TestClient):
    auth = register_and_login(client, email="dash@example.com")
    client.post(
        "/api/v1/interviews",
        headers=auth["headers"],
        json={
            "job_role": "Backend Developer",
            "difficulty_level": "Intermediate",
            "interview_type": "Technical Interview",
            "total_questions": 3,
        },
    )
    dash_resp = client.get("/api/v1/dashboard/summary", headers=auth["headers"])
    assert dash_resp.status_code == 200
    body = dash_resp.json()
    assert body["total_interviews"] == 1
    assert body["completed_interviews"] == 0
    assert len(body["recent_interviews"]) == 1


def test_ten_unique_questions_per_role_and_clear_answer_and_delete(client: TestClient):
    owner = register_and_login(client, email="tenq@example.com")
    other = register_and_login(client, email="tenq_other@example.com")

    resp = client.post(
        "/api/v1/interviews",
        headers=owner["headers"],
        json={
            "job_role": "Java Developer",
            "difficulty_level": "Intermediate",
            "interview_type": "Mixed Interview",
            "total_questions": 10,
        },
    )
    assert resp.status_code == 201
    iv = resp.json()
    questions = iv["questions"]
    assert len(questions) == 10
    unique_texts = {q["question_text"] for q in questions}
    assert len(unique_texts) == 10
    assert not any("Round #" in q["question_text"] for q in questions)

    # Save and then clear answer
    q1_id = questions[0]["id"]
    client.post(
        f"/api/v1/interviews/{iv['id']}/answers",
        headers=owner["headers"],
        json={"question_id": q1_id, "answer_text": "Initial answer", "time_spent_seconds": 10},
    )
    cleared = client.post(
        f"/api/v1/interviews/{iv['id']}/answers",
        headers=owner["headers"],
        json={"question_id": q1_id, "answer_text": "   ", "time_spent_seconds": 0},
    )
    assert cleared.status_code == 200
    assert cleared.json()["answer_text"] == ""

    # Other user cannot delete
    forbid_del = client.delete(f"/api/v1/interviews/{iv['id']}", headers=other["headers"])
    assert forbid_del.status_code == 403

    # Owner can delete
    ok_del = client.delete(f"/api/v1/interviews/{iv['id']}", headers=owner["headers"])
    assert ok_del.status_code == 200
    assert client.get(f"/api/v1/interviews/{iv['id']}", headers=owner["headers"]).status_code == 404
