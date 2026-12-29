"""Only implemented endpoints are registered. Planned ones live in docs/api/openapi.yaml."""

from fastapi import APIRouter

from app.api.v1.artifacts import router as artifact_router
from app.api.v1.audit import router as audit_router
from app.api.v1.cases import router as case_router
from app.api.v1.identity import router as identity_router
from app.api.v1.membership import router as membership_router
from app.api.v1.platform import router as platform_router
from app.api.v1.workspaces import router as workspace_router
from app.schemas.errors import ApiError

router = APIRouter(prefix="/api/v1")
router.include_router(platform_router)
for protected_router in (
    identity_router,
    workspace_router,
    membership_router,
    case_router,
    artifact_router,
    audit_router,
):
    router.include_router(
        protected_router,
        responses={
            429: {
                "model": ApiError,
                "description": "Rate limit exceeded",
                "headers": {"Retry-After": {"schema": {"type": "integer", "minimum": 1}}},
            }
        },
    )
