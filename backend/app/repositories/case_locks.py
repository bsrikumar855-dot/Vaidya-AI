from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import Connection, Engine, func, select
from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from vaidya_contracts.models import ErrorCode


class CaseStorageBusy(AppError):
    def __init__(self) -> None:
        super().__init__(
            409,
            ErrorCode.CONFLICT,
            "Case storage is busy. Retry shortly.",
            headers={"Retry-After": "1"},
        )


def lock_case_change(db: Session, case_id: UUID) -> None:
    key = func.hashtextextended(f"case-storage:{case_id}", 0)
    if not db.scalar(select(func.pg_try_advisory_xact_lock(key))):
        raise CaseStorageBusy()


@contextmanager
def session_lock(connection: Connection, name: str, *, shared: bool = False) -> Iterator[None]:
    key = func.hashtextextended(name, 0)
    acquire = func.pg_try_advisory_lock_shared if shared else func.pg_try_advisory_lock
    release = func.pg_advisory_unlock_shared if shared else func.pg_advisory_unlock
    acquired = connection.scalar(select(acquire(key)))
    connection.commit()
    if not acquired:
        raise CaseStorageBusy()
    try:
        yield
    finally:
        try:
            connection.rollback()
            connection.execute(select(release(key)))
            connection.commit()
        except Exception:
            connection.invalidate()
            raise


@contextmanager
def case_storage_session(db: Session, case_id: UUID, *, shared: bool = False) -> Iterator[Session]:
    # Keep the case lock across transactions without holding a transaction during object I/O.
    bind = db.get_bind()
    db.rollback()
    if not isinstance(bind, Engine):
        raise RuntimeError("Case storage operations require a PostgreSQL engine.")
    with (
        bind.connect() as connection,
        session_lock(connection, f"case-storage:{case_id}", shared=shared),
        Session(connection, expire_on_commit=False) as locked,
    ):
        yield locked
