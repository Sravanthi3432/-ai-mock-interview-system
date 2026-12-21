"""Tests for authentication and user profile endpoints."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_user_registration_success(client: TestClient):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Priya Verma",
            "email": "priya@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert "access_token" in body
    assert body["user"]["email"] == "priya@example.com"
    assert body["user"]["full_name"] == "Priya Verma"


def test_duplicate_email_registration_rejected(client: TestClient):
    register_and_login(client, email="dup@example.com")
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Duplicate User",
            "email": "dup@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert response.status_code == 409


def test_login_and_logout_revokes_token(client: TestClient):
    register_and_login(client, email="login@example.com", password="Password123")

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "Password123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "login@example.com"

    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    # Revoked token should now be rejected
    after_logout = client.get("/api/v1/auth/me", headers=headers)
    assert after_logout.status_code == 401


def test_invalid_login_rejected(client: TestClient):
    register_and_login(client, email="wrong@example.com", password="Password123")
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "wrong@example.com", "password": "WrongPassword9"},
    )
    assert resp.status_code == 401


def test_profile_get_and_update(client: TestClient):
    auth = register_and_login(client, full_name="Neha Patel", email="neha@example.com")
    headers = auth["headers"]

    get_resp = client.get("/api/v1/profile", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["full_name"] == "Neha Patel"

    update_resp = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "full_name": "Neha R. Patel",
            "target_role": "Python Developer",
            "experience_level": "Fresher / Student",
            "bio": "Computer Science graduate preparing for backend roles.",
            "primary_skills": "Python, FastAPI, MySQL, LangChain",
            "linkedin_url": "https://linkedin.com/in/neha-patel",
            "github_url": "https://github.com/nehapatel",
        },
    )
    assert update_resp.status_code == 200
    updated = update_resp.json()
    assert updated["full_name"] == "Neha R. Patel"
    assert updated["target_role"] == "Python Developer"
    assert updated["github_url"] == "https://github.com/nehapatel"


def test_private_routes_require_auth(client: TestClient):
    resp = client.get("/api/v1/profile")
    assert resp.status_code == 401


def test_login_rate_limiting_blocks_after_max_failures(client: TestClient):
    register_and_login(client, email="ratelimit@example.com", password="Password123")

    for _ in range(5):
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@example.com", "password": "WrongPassword9"},
        )
        assert bad.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@example.com", "password": "Password123"},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_production_secret_key_validation_rejects_default():
    import pytest
    from app.core.config import Settings

    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(APP_ENV="production", SECRET_KEY="change-this-to-a-long-random-secret-key-in-production")

    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(APP_ENV="production", SECRET_KEY="too-short-key")


def test_unknown_html_page_returns_404(client: TestClient):
    resp = client.get("/this-page-does-not-exist.html")
    assert resp.status_code == 404
