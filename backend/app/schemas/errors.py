from pydantic import BaseModel

from vaidya_contracts.models import ErrorCode


class ApiErrorBody(BaseModel):
    code: ErrorCode
    message: str
    correlation_id: str
    details: dict[str, str | int | float | bool | None]


class ApiError(BaseModel):
    error: ApiErrorBody
