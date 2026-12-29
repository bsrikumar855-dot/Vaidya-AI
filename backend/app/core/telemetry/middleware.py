import logging
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.exceptions.errors import error_response
from app.core.telemetry.logging import correlation_id_var
from vaidya_contracts.models import ErrorCode

HEADER = "X-Correlation-ID"
logger = logging.getLogger("app.request")


def _correlation_id(raw: str | None) -> str:
    """Accept a caller's UUID; replace anything else so logs cannot be injected into."""
    try:
        return str(uuid.UUID(raw or ""))
    except ValueError:
        return str(uuid.uuid4())


class RequestContextMiddleware:
    """Correlation id, access log and last-resort error envelope."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        correlation_id = _correlation_id(Headers(scope=scope).get(HEADER))
        token = correlation_id_var.set(correlation_id)
        started = time.perf_counter()
        status: int | None = None

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers[HEADER] = correlation_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers.setdefault("Cache-Control", "no-store")
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            logger.exception("unhandled error")
            if status is not None:
                raise
            response = error_response(500, ErrorCode.INTERNAL_ERROR, "Internal server error.")
            await response(scope, receive, send_with_id)
        finally:
            route_template = getattr(scope.get("route"), "path", None)
            logger.info(
                "request",
                extra={
                    "fields": {
                        "method": scope["method"],
                        "path": route_template if isinstance(route_template, str) else "unmatched",
                        "status": status,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                    }
                },
            )
            correlation_id_var.reset(token)
