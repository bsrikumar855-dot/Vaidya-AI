import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.core.security.oidc import LoginAttempt, OidcProvider, invalid_identity
from app.database.models import utcnow
from app.repositories import identity
from app.repositories.audit import record_event
from app.schemas.identity import SessionMembership, SessionView
from vaidya_contracts.models import ErrorCode

LOGIN_SECONDS = 600
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")


def token_format(value: str | None) -> bool:
    return value is not None and TOKEN_PATTERN.fullmatch(value) is not None


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    user_id: UUID
    display_name: str
    expires_at: datetime
    token_hash: str
    csrf_token: str
    cursor_key: bytes


def _digest(token: str, purpose: str) -> str:
    return hashlib.sha256(f"{purpose}:{token}".encode("ascii")).hexdigest()


def sign_in_start(db: Session, settings: Settings) -> tuple[str, str]:
    provider = OidcProvider(settings)
    attempt = LoginAttempt.create()
    authorization_url = provider.authorization_url(attempt)
    identity.save_login(
        db,
        state_hash=_digest(attempt.state, "oidc-state"),
        proof=identity.LoginProof(attempt.nonce, attempt.verifier),
        expires_at=utcnow() + timedelta(seconds=LOGIN_SECONDS),
    )
    db.commit()
    return authorization_url, attempt.state


def _audit(
    db: Session,
    *,
    action: str,
    outcome: str,
    user_id: UUID | None = None,
    reason: str | None = None,
) -> None:
    record_event(
        db,
        action=action,
        outcome=outcome,
        resource_type="session",
        user_id=user_id,
        reason=reason,
    )


def _state_failure(db: Session) -> AppError:
    _audit(db, action="auth.sign_in", outcome="DENIED", reason="invalid_request_state")
    db.commit()
    return AppError(400, ErrorCode.VALIDATION_FAILED, "Sign-in could not be verified. Start again.")


def sign_in_finish(
    db: Session,
    settings: Settings,
    *,
    code: str | None,
    state: str | None,
    state_cookie: str | None,
    previous_session: str | None,
) -> str:
    if (
        state is None
        or state_cookie is None
        or not token_format(state)
        or not token_format(state_cookie)
    ):
        raise _state_failure(db)
    if not hmac.compare_digest(state, state_cookie):
        raise _state_failure(db)
    proof = identity.consume_login(db, _digest(state, "oidc-state"))
    if not proof:
        raise _state_failure(db)
    # Commit the one-time claim before making an external request.
    db.commit()
    if not code:
        raise _state_failure(db)
    try:
        verified = OidcProvider(settings).exchange(code, verifier=proof.verifier, nonce=proof.nonce)
    except AppError as exc:
        _audit(
            db,
            action="auth.sign_in",
            outcome="DENIED" if exc.status == 401 else "FAILURE",
            reason="identity_rejected" if exc.status == 401 else "provider_unavailable",
        )
        db.commit()
        raise
    user = identity.upsert_user(db, verified)
    if not user:
        _audit(db, action="auth.sign_in", outcome="DENIED", reason="inactive_user")
        db.commit()
        raise invalid_identity()
    if previous_session and token_format(previous_session):
        identity.remove_session(db, _digest(previous_session, "session"))
    session_token = secrets.token_urlsafe(32)
    identity.new_session(
        db,
        token_hash=_digest(session_token, "session"),
        user_id=user.id,
        expires_at=utcnow() + timedelta(seconds=settings.session_lifetime_seconds),
    )
    _audit(db, action="auth.sign_in", outcome="SUCCESS", user_id=user.id)
    db.commit()
    return session_token


def check_session(db: Session, token: str) -> AuthenticatedSession:
    token_hash = _digest(token, "session")
    result = identity.find_session(db, token_hash)
    if not result:
        raise AppError(401, ErrorCode.UNAUTHENTICATED, "Sign in to continue.")
    session, user = result
    return AuthenticatedSession(
        user_id=user.id,
        display_name=user.display_name or "Researcher",
        expires_at=session.expires_at,
        token_hash=token_hash,
        csrf_token=_digest(token, "csrf"),
        cursor_key=bytes.fromhex(_digest(token, "cursor")),
    )


def check_csrf(db: Session, current: AuthenticatedSession, supplied: str | None) -> None:
    if (
        supplied
        and len(supplied) == 64
        and supplied.isascii()
        and hmac.compare_digest(supplied, current.csrf_token)
    ):
        return
    _audit(db, action="auth.csrf_check", outcome="DENIED", user_id=current.user_id)
    db.commit()
    raise AppError(
        403, ErrorCode.FORBIDDEN, "The request could not be verified. Refresh and retry."
    )


def describe_session(db: Session, current: AuthenticatedSession) -> SessionView:
    return SessionView(
        user_id=current.user_id,
        display_name=current.display_name,
        expires_at=current.expires_at,
        csrf_token=current.csrf_token,
        memberships=[
            SessionMembership.model_validate({"workspace_id": row.workspace_id, "roles": row.roles})
            for row in identity.active_memberships(db, current.user_id)
        ],
    )


def sign_out(db: Session, current: AuthenticatedSession) -> None:
    identity.remove_session(db, current.token_hash)
    _audit(db, action="auth.sign_out", outcome="SUCCESS", user_id=current.user_id)
    db.commit()
