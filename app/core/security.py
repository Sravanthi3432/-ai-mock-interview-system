"""Password hashing, JWT token generation/verification, and persistent token revocation."""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import uuid4

import bcrypt
import jwt
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.revoked_token import RevokedToken


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def create_access_token(
    subject: str | int,
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[dict[str, Any]] = None,
) -> str:
    """Create a signed JWT access token with unique jti for logout support."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

    payload: dict[str, Any] = {
        "sub": str(subject),
        "jti": str(uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str, db: Optional[Session] = None) -> dict[str, Any]:
    """Decode and validate a JWT access token, checking signature, expiry, and DB revocation."""
    settings = get_settings()
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    jti = payload.get("jti")
    if jti and db is not None and is_token_revoked(db, jti):
        raise jwt.InvalidTokenError("Token has been logged out.")
    return payload


def revoke_token(db: Session, token: str) -> None:
    """Persist a revoked JWT's jti in the database until its natural expiration."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_exp": False},
        )
    except jwt.InvalidTokenError:
        return

    jti = payload.get("jti")
    exp_ts = float(payload.get("exp", 0))
    if not jti:
        return

    now = datetime.now(timezone.utc)
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if exp_ts else now

    # Prune already-expired revocation rows
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))

    existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if not existing:
        db.add(RevokedToken(jti=jti, expires_at=expires_at))
    db.commit()


def is_token_revoked(db: Session, jti: str) -> bool:
    """Check whether a token's jti is recorded in the revoked_tokens table."""
    existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    return existing is not None
