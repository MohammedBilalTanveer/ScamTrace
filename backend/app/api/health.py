from fastapi import APIRouter, Depends

from app.api.deps import get_container
from app.core.container import Container
from app.services import content_repo

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def ready(container: Container = Depends(get_container)) -> dict:
    # Never calls Gemini or any paid provider: only checks local configuration and content.
    try:
        content_ok = bool(content_repo.scenarios()) and bool(content_repo.radar().patterns)
    except Exception:
        content_ok = False
    return {
        "status": "ready" if content_ok else "degraded",
        "version": container.settings.app_version,
        "checks": {"config": True, "content": content_ok},
    }
