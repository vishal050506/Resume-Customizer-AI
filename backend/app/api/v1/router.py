from fastapi import APIRouter

from app.api.v1.endpoints import auth, health, history, resumes

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(history.router, prefix="/history", tags=["history"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["resumes"])
