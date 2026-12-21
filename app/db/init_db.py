"""Database table initialization helper."""

from app.db.base import Base
from app.db.session import engine

# Ensure all models are imported so SQLAlchemy registers every table on Base.metadata
import app.models  # noqa: F401


def init_db() -> None:
    """Create all database tables if they do not already exist."""
    Base.metadata.create_all(bind=engine)
