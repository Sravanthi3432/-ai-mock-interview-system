"""SQLAlchemy engine, session factory, and FastAPI dependency."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import BASE_DIR, get_settings


def _build_engine():
    settings = get_settings()
    db_url = settings.DATABASE_URL

    if db_url.startswith("sqlite"):
        # Ensure parent directory exists for file-based SQLite dev database
        if ":///" in db_url and ":memory:" not in db_url:
            rel_path = db_url.split(":///", 1)[1]
            db_file = Path(rel_path)
            if not db_file.is_absolute():
                db_file = BASE_DIR / rel_path
            db_file.parent.mkdir(parents=True, exist_ok=True)
            db_url = f"sqlite:///{db_file.as_posix()}"
        return create_engine(db_url, connect_args={"check_same_thread": False})

    # MySQL / other production databases
    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_recycle=1800,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and ensure closure."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
