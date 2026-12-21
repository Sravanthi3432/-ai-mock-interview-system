"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent

INSECURE_SECRET_DEFAULTS = {
    "dev-insecure-change-in-production-95ede9b2-277f-472b-981d",
    "change-this-to-a-long-random-secret-key-in-production",
    "secret",
    "changeme",
}


class Settings(BaseSettings):
    """Typed application configuration using environment variables and .env."""

    APP_NAME: str = "AI Mock Interview System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-insecure-change-in-production-95ede9b2-277f-472b-981d"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # Comma-separated allowed CORS origins
    ALLOWED_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000"

    # Login rate limiting
    LOGIN_RATE_LIMIT_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Primary database URL (MySQL in production/setup; SQLite overridable for quick local dev/tests)
    DATABASE_URL: str = "sqlite:///./data/dev_local.db"

    # Google Gemini API settings
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    AI_MOCK_MODE: bool = False

    # Storage paths
    UPLOAD_DIR: str = "data/uploads"
    CHROMA_DB_DIR: str = "data/chroma_db"
    KNOWLEDGE_BASE_DIR: str = "data/knowledge_base"
    MAX_UPLOAD_SIZE_MB: int = 5

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secret_key(self) -> "Settings":
        """Fail fast if running in production with a weak or default SECRET_KEY."""
        if self.APP_ENV.strip().lower() == "production":
            key = (self.SECRET_KEY or "").strip()
            if key in INSECURE_SECRET_DEFAULTS or len(key) < 32:
                raise ValueError(
                    "In production (APP_ENV=production), SECRET_KEY must be set to a unique "
                    "cryptographically random value of at least 32 characters."
                )
        return self

    @property
    def cors_origins(self) -> list[str]:
        origins = [item.strip() for item in (self.ALLOWED_ORIGINS or "").split(",") if item.strip()]
        return origins or ["http://127.0.0.1:8000"]

    @property
    def upload_path(self) -> Path:
        path = BASE_DIR / self.UPLOAD_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def chroma_path(self) -> Path:
        path = BASE_DIR / self.CHROMA_DB_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def knowledge_base_path(self) -> Path:
        path = BASE_DIR / self.KNOWLEDGE_BASE_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def use_mock_ai(self) -> bool:
        """Use safe deterministic mock AI when explicitly enabled or API key is missing."""
        key = (self.GEMINI_API_KEY or "").strip()
        return self.AI_MOCK_MODE or not key or key == "your-google-gemini-api-key-here"


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
