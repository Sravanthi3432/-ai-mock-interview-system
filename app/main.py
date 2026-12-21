"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import BASE_DIR, get_settings
from app.core.exceptions import register_exception_handlers
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Validate runtime security, initialize database tables, and prepare directories."""
    settings = get_settings()
    settings.validate_production_secret_key()
    settings.upload_path
    settings.chroma_path
    settings.knowledge_base_path
    init_db()
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    settings.validate_production_secret_key()

    app = FastAPI(
        title=settings.APP_NAME,
        description="AI-powered mock interview platform with Gemini evaluation, Resume Analysis, and RAG Prep Assistant.",
        version="1.0.0",
        lifespan=lifespan,
    )

    origins = settings.cors_origins
    allow_credentials = "*" not in origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router)

    @app.get("/api/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "ai_mode": "mock" if settings.use_mock_ai else "gemini"}

    frontend_dir = BASE_DIR / "frontend"
    if frontend_dir.exists():
        assets_dir = frontend_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/", include_in_schema=False)
        def serve_index():
            return FileResponse(str(frontend_dir / "index.html"))

        @app.get("/{page_name}.html", include_in_schema=False)
        def serve_html_page(page_name: str):
            target = (frontend_dir / f"{page_name}.html").resolve()
            if target.parent == frontend_dir.resolve() and target.is_file():
                return FileResponse(str(target))
            raise HTTPException(status_code=404, detail="Page not found.")

    return app


app = create_app()
