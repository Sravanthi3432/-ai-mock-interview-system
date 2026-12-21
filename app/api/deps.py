"""FastAPI authentication and authorization dependencies."""

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Extract and require a Bearer JWT token from the Authorization header."""
    if not credentials or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise UnauthorizedError("Missing or invalid Authorization header.")
    return credentials.credentials


def get_current_user(
    token: str = Depends(get_current_token),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and validate the currently authenticated user from the JWT token."""
    try:
        payload = decode_access_token(token, db=db)
        user_id = int(payload.get("sub", 0))
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    user = db.scalar(select(User).where(User.id == user_id))
    if not user or not user.is_active:
        raise UnauthorizedError("User account not found or inactive.")
    return user
