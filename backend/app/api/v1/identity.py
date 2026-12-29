from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies import (
    SESSION_COOKIE,
    get_db_session,
    limit_login,
    request_settings,
    require_csrf_session,
    require_session,
)
from app.config.settings import Settings
from app.schemas.identity import SessionView
from app.services.identity import (
    LOGIN_SECONDS,
    AuthenticatedSession,
    describe_session,
    sign_in_finish,
    sign_in_start,
    sign_out,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
LOGIN_COOKIE = "vaidya_oidc_state"
CALLBACK_PATH = "/api/v1/auth/callback"


@router.get(
    "/login",
    response_class=RedirectResponse,
    status_code=303,
    operation_id="startLogin",
    dependencies=[Depends(limit_login)],
)
def start_login(
    db: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(request_settings)],
) -> RedirectResponse:
    destination, state = sign_in_start(db, settings)
    response = RedirectResponse(destination, status_code=303)
    response.set_cookie(
        LOGIN_COOKIE,
        state,
        max_age=LOGIN_SECONDS,
        path=CALLBACK_PATH,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get(
    "/callback",
    response_class=RedirectResponse,
    status_code=303,
    operation_id="completeLogin",
    dependencies=[Depends(limit_login)],
)
def complete_login(
    request: Request,
    db: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(request_settings)],
    code: Annotated[str | None, Query(min_length=1, max_length=4096)] = None,
    state: Annotated[str | None, Query(max_length=128)] = None,
) -> RedirectResponse:
    token = sign_in_finish(
        db,
        settings,
        code=code,
        state=state,
        state_cookie=request.cookies.get(LOGIN_COOKIE),
        previous_session=request.cookies.get(SESSION_COOKIE),
    )
    response = RedirectResponse(settings.oidc_return_url, status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_lifetime_seconds,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(LOGIN_COOKIE, path=CALLBACK_PATH, secure=True, httponly=True)
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get("/session", operation_id="getSession")
def get_session(
    current: Annotated[AuthenticatedSession, Depends(require_session)],
    db: Annotated[Session, Depends(get_db_session)],
) -> SessionView:
    return describe_session(db, current)


@router.delete("/session", status_code=204, operation_id="endSession")
def end_session(
    current: Annotated[AuthenticatedSession, Depends(require_csrf_session)],
    db: Annotated[Session, Depends(get_db_session)],
) -> Response:
    sign_out(db, current)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, secure=True, httponly=True)
    return response
