"""Only implemented endpoints are registered. Planned ones live in docs/api/openapi.yaml."""

from fastapi import APIRouter

from app.api.v1.artifacts import router as artifact_router
from app.api.v1.audit import router as audit_router
from app.api.v1.cases import router as case_router
from app.api.v1.identity import router as identity_router
from app.api.v1.membership import router as membership_router
from app.api.v1.platform import router as platform_router
from app.api.v1.workspaces import router as workspace_router

router = APIRouter(prefix="/api/v1")
router.include_router(platform_router)
router.include_router(identity_router)
router.include_router(workspace_router)
router.include_router(membership_router)
router.include_router(case_router)
router.include_router(artifact_router)
router.include_router(audit_router)
