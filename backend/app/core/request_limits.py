import asyncio
import re
from hashlib import sha256

from redis import Redis
from redis.exceptions import RedisError
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.exceptions.errors import AppError, error_response
from vaidya_contracts.models import ErrorCode

GENERAL_BODY_BYTES = 64 * 1024
_ARTIFACT_UPLOAD = re.compile(r"/api/v1/workspaces/[^/]+/cases/[^/]+/artifacts")
_WINDOW_MS = 60_000
_RESERVE = """
local count = redis.call('INCR', KEYS[1])
local ttl = redis.call('PTTL', KEYS[1])
if ttl < 0 then
    redis.call('PEXPIRE', KEYS[1], ARGV[2])
    ttl = tonumber(ARGV[2])
end
if count <= tonumber(ARGV[1]) then
    return 0
end
return math.max(1, math.ceil(ttl / 1000))
"""


class RequestLimiter:
    def __init__(self, client: Redis) -> None:
        self.client = client

    def close(self) -> None:
        self.client.close()

    def reserve(self, bucket: str, subject: str, limit: int) -> None:
        digest = sha256(subject.encode()).hexdigest()
        try:
            retry_after = self.client.eval(
                _RESERVE, 1, f"vaidya:request-limit:v1:{bucket}:{digest}", limit, _WINDOW_MS
            )
        except RedisError:
            raise limiter_unavailable() from None
        if not isinstance(retry_after, int) or retry_after < 0:
            raise limiter_unavailable()
        if retry_after:
            raise AppError(
                429,
                ErrorCode.RATE_LIMITED,
                "Too many requests. Retry after the indicated delay.",
                headers={"Retry-After": str(retry_after)},
            )


def limiter_unavailable() -> AppError:
    return AppError(503, ErrorCode.DEPENDENCY_UNAVAILABLE, "Request limits are unavailable.")


class RequestBodyLimit:
    """Bound ordinary API bodies before validation. Uploads have a separate streaming cap."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or not scope["path"].startswith("/api/v1/")
            or (scope["method"] == "POST" and _ARTIFACT_UPLOAD.fullmatch(scope["path"]))
        ):
            await self.app(scope, receive, send)
            return
        body = bytearray()
        try:
            async with asyncio.timeout(15):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > GENERAL_BODY_BYTES:
                        response = error_response(
                            413, ErrorCode.PAYLOAD_TOO_LARGE, "The request body is too large."
                        )
                        await response(scope, receive, send)
                        return
                    body.extend(chunk)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            response = error_response(
                408, ErrorCode.VALIDATION_FAILED, "The request body timed out."
            )
            await response(scope, receive, send)
            return

        consumed = False

        async def replay() -> Message:
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
