"""One error envelope for every failure (docs/api/ERROR_CODES.md)."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.telemetry.logging import correlation_id_var
from app.schemas.errors import ApiError, ApiErrorBody
from vaidya_contracts.models import ErrorCode

Details = dict[str, str | int | float | bool | None]

_CODE_BY_STATUS = {
    400: ErrorCode.VALIDATION_FAILED,
    401: ErrorCode.UNAUTHENTICATED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.NOT_FOUND,
    409: ErrorCode.CONFLICT,
    413: ErrorCode.PAYLOAD_TOO_LARGE,
    415: ErrorCode.UNSUPPORTED_MEDIA_TYPE,
    429: ErrorCode.RATE_LIMITED,
    501: ErrorCode.NOT_IMPLEMENTED,
    503: ErrorCode.DEPENDENCY_UNAVAILABLE,
}


class AppError(Exception):
    """Expected failure raised by services. The message is shown to clients."""

    def __init__(
        self,
        status: int,
        code: ErrorCode,
        message: str,
        details: Details | None = None,
        *,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message
        self.details = details or {}
        self.headers = headers or {}


def error_response(
    status: int, code: ErrorCode, message: str, details: Details | None = None
) -> JSONResponse:
    body = ApiErrorBody(
        code=code,
        message=message,
        correlation_id=correlation_id_var.get() or "",
        details=details or {},
    )
    return JSONResponse(ApiError(error=body).model_dump(mode="json"), status_code=status)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        response = error_response(exc.status, exc.code, exc.message, exc.details)
        response.headers.update(exc.headers)
        return response

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Field paths and rule names only: rejected values may be clinical content.
        details: Details = {".".join(map(str, e["loc"])): e["type"] for e in exc.errors()}
        return error_response(
            422, ErrorCode.VALIDATION_FAILED, "Request validation failed.", details
        )

    @app.exception_handler(HTTPException)
    async def _http(_: Request, exc: HTTPException) -> JSONResponse:
        code = _CODE_BY_STATUS.get(
            exc.status_code,
            ErrorCode.INTERNAL_ERROR if exc.status_code >= 500 else ErrorCode.VALIDATION_FAILED,
        )
        response = error_response(exc.status_code, code, str(exc.detail))
        response.headers.update(exc.headers or {})
        return response
