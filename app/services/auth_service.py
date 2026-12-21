"""Authentication business logic service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.rate_limiter import login_rate_limiter
from app.core.security import create_access_token, hash_password, revoke_token, verify_password
from app.models.user import User, UserProfile
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest, UserSummary


def register_user(db: Session, payload: UserRegisterRequest) -> TokenResponse:
    """Register a new user, initialize an empty profile, and return an auth token."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise ConflictError("An account with this email already exists.")

    user = User(
        full_name=payload.full_name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(user_id=user.id)
    db.add(profile)
    db.commit()
    db.refresh(user)

    settings = get_settings()
    token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserSummary.model_validate(user),
    )


def login_user(db: Session, payload: UserLoginRequest, client_ip: str = "unknown") -> TokenResponse:
    """Authenticate an existing user with rate limiting and issue a JWT access token."""
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    rate_key = f"{client_ip}:{normalized_email}"

    login_rate_limiter.check_allowed(
        key=rate_key,
        max_attempts=settings.LOGIN_RATE_LIMIT_ATTEMPTS,
        window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
    )

    user = db.scalar(select(User).where(User.email == normalized_email))
    if not user or not verify_password(payload.password, user.password_hash):
        login_rate_limiter.record_failure(rate_key, settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS)
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise UnauthorizedError("This account is inactive.")

    login_rate_limiter.reset_key(rate_key)
    token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserSummary.model_validate(user),
    )


def logout_user(db: Session, token: str) -> None:
    """Persistently revoke the provided bearer token."""
    revoke_token(db, token)
