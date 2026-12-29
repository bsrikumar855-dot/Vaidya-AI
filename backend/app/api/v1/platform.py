from fastapi import APIRouter, Request, Response

from app.schemas.platform import Capabilities, Liveness, Readiness
from app.services.capabilities import get_capabilities
from app.services.readiness import check_readiness

router = APIRouter(tags=["platform"])


@router.get("/health/live", operation_id="getLiveness")
async def live() -> Liveness:
    """The process is running. Checks no dependency, so an outage cannot cause restarts."""
    return Liveness()


@router.get("/health/ready", operation_id="getReadiness", responses={503: {"model": Readiness}})
async def ready(request: Request, response: Response) -> Readiness:
    """Required dependencies are reachable and the database schema is current."""
    result = await check_readiness(request.app.state.settings, request.app.state.db_engine)
    if result.status != "ready":
        response.status_code = 503
    return result


@router.get("/capabilities", operation_id="getCapabilities")
async def capabilities(request: Request) -> Capabilities:
    """What is implemented and available, including everything that is not."""
    return await get_capabilities(request.app.state.settings)
