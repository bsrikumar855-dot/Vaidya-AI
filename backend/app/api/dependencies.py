from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request, Security
from fastapi.security import APIKeyCookie
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.config.settings import AppEnv, Settings
from app.core.exceptions.errors import AppError
from app.core.request_limits import RequestLimiter, limiter_unavailable
from app.repositories.identity import active_memberships
from app.services.identity import AuthenticatedSession, check_csrf, check_session, token_format
from vaidya_contracts.models import ErrorCode

SESSION_COOKIE = "vaidya_session"
session_cookie = APIKeyCookie(name=SESSION_COOKIE, scheme_name="oidc", auto_error=False)


def request_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_db_session(request: Request) -> Iterator[Session]:
    engine = request.app.state.db_engine
    if not engine:
        raise AppError(503, ErrorCode.DEPENDENCY_UNAVAILABLE, "The database is unavailable.")
    with Session(engine) as db:
        try:
            yield db
        except OperationalError:
            raise AppError(
                503, ErrorCode.DEPENDENCY_UNAVAILABLE, "The database is unavailable."
            ) from None


def session_token(token: Annotated[str | None, Security(session_cookie)]) -> str:
    if token is None or not token_format(token):
        raise AppError(401, ErrorCode.UNAUTHENTICATED, "Sign in to continue.")
    return token


def _limiter(request: Request) -> RequestLimiter | None:
    limiter: RequestLimiter | None = request.app.state.request_limiter
    if limiter is None and request_settings(request).app_env is AppEnv.PRODUCTION:
        raise limiter_unavailable()
    return limiter


def limit_login(request: Request) -> None:
    limiter = _limiter(request)
    if limiter is None:
        if request_settings(request).app_env is not AppEnv.TEST:
            raise limiter_unavailable()
        return
    peer = request.client.host if request.client else "unknown"
    bucket = "login-callback" if request.url.path.endswith("/callback") else "login-start"
    limiter.reserve(bucket, peer, request_settings(request).login_requests_per_minute)


def require_session(
    request: Request,
    token: Annotated[str, Depends(session_token)],
    db: Annotated[Session, Depends(get_db_session)],
) -> AuthenticatedSession:
    current = check_session(db, token)
    limiter = _limiter(request)
    if limiter is None:
        return current
    settings = request_settings(request)
    limiter.reserve("user", str(current.user_id), settings.user_requests_per_minute)
    workspace = request.path_params.get("workspace_id")
    if workspace is not None:
        try:
            workspace_id = UUID(workspace)
        except ValueError:
            return current
        if any(row.workspace_id == workspace_id for row in active_memberships(db, current.user_id)):
            limiter.reserve("workspace", str(workspace_id), settings.workspace_requests_per_minute)
    return current


def require_csrf_session(
    current: Annotated[AuthenticatedSession, Depends(require_session)],
    db: Annotated[Session, Depends(get_db_session)],
    csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> AuthenticatedSession:
    check_csrf(db, current, csrf_token)
    return current
