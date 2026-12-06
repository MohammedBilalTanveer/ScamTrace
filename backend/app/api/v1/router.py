from fastapi import APIRouter

from app.api.v1 import analyze, content, transcribe

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(analyze.router)
api_router.include_router(transcribe.router)
api_router.include_router(content.router)
