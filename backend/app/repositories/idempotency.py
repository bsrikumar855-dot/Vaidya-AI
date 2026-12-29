from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from vaidya_contracts.models import ErrorCode


def lock_creation(db: Session, scope: str, key: str) -> None:
    """Keep concurrent retries from blocking on the creation transaction."""
    acquired = db.scalar(
        text("SELECT pg_try_advisory_xact_lock(hashtextextended(:operation, 0))"),
        {"operation": f"{scope}:{key}"},
    )
    if not acquired:
        raise AppError(
            409,
            ErrorCode.CONFLICT,
            "A request with this key is still in progress.",
            headers={"Retry-After": "1"},
        )
