from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.security.oidc import VerifiedIdentity
from app.database import User, Workspace, WorkspaceMember, set_tenant_context
from app.database.models import AuthSession, OidcLoginAttempt


@dataclass(frozen=True, slots=True)
class LoginProof:
    nonce: str
    verifier: str


def save_login(db: Session, *, state_hash: str, proof: LoginProof, expires_at: datetime) -> None:
    db.execute(delete(OidcLoginAttempt).where(OidcLoginAttempt.expires_at <= func.now()))
    db.add(
        OidcLoginAttempt(
            state_hash=state_hash,
            nonce=proof.nonce,
            verifier=proof.verifier,
            expires_at=expires_at,
        )
    )


def consume_login(db: Session, state_hash: str) -> LoginProof | None:
    attempt = db.execute(
        delete(OidcLoginAttempt)
        .where(OidcLoginAttempt.state_hash == state_hash, OidcLoginAttempt.expires_at > func.now())
        .returning(OidcLoginAttempt.nonce, OidcLoginAttempt.verifier)
    ).one_or_none()
    return LoginProof(attempt.nonce, attempt.verifier) if attempt else None


def upsert_user(db: Session, identity: VerifiedIdentity) -> User | None:
    return db.scalar(
        insert(User)
        .values(
            oidc_issuer=identity.issuer,
            oidc_subject=identity.subject,
            email=identity.email,
            display_name=identity.display_name,
        )
        .on_conflict_do_update(
            index_elements=[User.oidc_issuer, User.oidc_subject],
            set_={
                "email": identity.email,
                "display_name": identity.display_name,
                "updated_at": func.now(),
            },
            where=User.status == "ACTIVE",
        )
        .returning(User)
    )


def new_session(db: Session, *, token_hash: str, user_id: UUID, expires_at: datetime) -> None:
    db.execute(delete(AuthSession).where(AuthSession.expires_at <= func.now()))
    db.add(AuthSession(token_hash=token_hash, user_id=user_id, expires_at=expires_at))


def find_session(db: Session, token_hash: str) -> tuple[AuthSession, User] | None:
    result = db.execute(
        select(AuthSession, User)
        .join(User, AuthSession.user_id == User.id)
        .where(
            AuthSession.token_hash == token_hash,
            AuthSession.expires_at > func.now(),
            User.status == "ACTIVE",
        )
    ).one_or_none()
    return (result[0], result[1]) if result is not None else None


def remove_session(db: Session, token_hash: str) -> None:
    db.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))


def active_memberships(db: Session, user_id: UUID) -> list[WorkspaceMember]:
    set_tenant_context(db.connection(), user_id=user_id)
    return list(
        db.scalars(
            select(WorkspaceMember)
            .join(Workspace, WorkspaceMember.workspace_id == Workspace.id)
            .where(
                WorkspaceMember.user_id == user_id,
                WorkspaceMember.status == "ACTIVE",
                Workspace.status == "ACTIVE",
            )
            .order_by(WorkspaceMember.workspace_id)
        )
    )
