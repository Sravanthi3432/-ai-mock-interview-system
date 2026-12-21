"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import auth, dashboard, evaluations, interviews, profile, rag, reports, resumes

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(dashboard.router)
api_router.include_router(interviews.router)
api_router.include_router(evaluations.router)
api_router.include_router(reports.router)
api_router.include_router(resumes.router)
api_router.include_router(rag.router)
