"""Authentication API routes."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_token, get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    MessageResponse,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserSummary,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new user account and issue a JWT token."""
    return auth_service.register_user(db, payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate user credentials (rate-limited) and issue a JWT token."""
    client_ip = request.client.host if request.client else "unknown"
    return auth_service.login_user(db, payload, client_ip=client_ip)


@router.post("/logout", response_model=MessageResponse)
def logout(
    token: str = Depends(get_current_token),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the current JWT access token persistently."""
    auth_service.logout_user(db, token)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)) -> UserSummary:
    """Return the currently authenticated user's basic account details."""
    return UserSummary.model_validate(current_user)
