"""Only implemented endpoints are registered. Planned ones live in docs/api/openapi.yaml."""

from fastapi import APIRouter

from app.api.v1.platform import router as platform_router

router = APIRouter(prefix="/api/v1")
router.include_router(platform_router)
