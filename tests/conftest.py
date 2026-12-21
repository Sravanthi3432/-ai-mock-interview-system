"""Pytest fixtures providing isolated test database and FastAPI TestClient."""

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Force safe mock mode and isolated SQLite during test discovery
os.environ.setdefault("AI_MOCK_MODE", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only-32bytes-minimum-padding")

import app.models  # noqa: F401, E402
from app.core.rate_limiter import login_rate_limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    login_rate_limiter.clear_all()
    yield
    login_rate_limiter.clear_all()


@pytest.fixture()
def db_session(tmp_path) -> Generator[Session, None, None]:
    """Create a fresh SQLite test database per test function."""
    db_file = tmp_path / "test_app.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a TestClient wired to the isolated test database session."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_login(
    client: TestClient,
    full_name: str = "Aarav Sharma",
    email: str = "aarav@example.com",
    password: str = "Password123",
) -> dict:
    """Helper to register a user and return auth headers + payload."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
        "user": data["user"],
        "token": data["access_token"],
    }
