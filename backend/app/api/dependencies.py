from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, Request, Security
from fastapi.security import APIKeyCookie
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.core.exceptions.errors import AppError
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


def require_session(
    token: Annotated[str, Depends(session_token)],
    db: Annotated[Session, Depends(get_db_session)],
) -> AuthenticatedSession:
    return check_session(db, token)


def require_csrf_session(
    current: Annotated[AuthenticatedSession, Depends(require_session)],
    db: Annotated[Session, Depends(get_db_session)],
    csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> AuthenticatedSession:
    check_csrf(db, current, csrf_token)
    return current
