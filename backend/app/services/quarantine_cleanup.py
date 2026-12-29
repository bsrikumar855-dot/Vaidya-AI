"""Inspect or reconcile redundant copies of accepted uploads."""

import argparse
import json
from contextlib import closing
from dataclasses import asdict, dataclass
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.database import build_engine
from app.repositories import artifacts
from app.repositories.case_locks import case_storage_session
from app.services.object_storage import ObjectStorage


@dataclass
class CleanupResult:
    selected: int
    confirmed: int = 0
    retry_needed: int = 0
    next_after: str | None = None


def reconcile_quarantine(
    db: Session,
    settings: Settings,
    *,
    apply: bool = False,
    limit: int = 25,
    after: UUID | None = None,
) -> CleanupResult:
    if not 1 <= limit <= 100:
        raise ValueError("Set the batch size between 1 and 100.")
    with db.begin():
        artifacts.use_quarantine_cleanup_role(db)
        candidates = artifacts.pending_quarantine_cleanup(db, limit + 1, after)
    batch = candidates[:limit]
    result = CleanupResult(
        selected=len(batch),
        next_after=str(batch[-1][0]) if len(candidates) > limit else None,
    )
    if not apply or not batch:
        return result

    with closing(ObjectStorage(settings)) as storage:
        for artifact, case, size, digest in batch:
            try:
                with case_storage_session(db, case, shared=True) as locked:
                    with locked.begin():
                        artifacts.use_quarantine_cleanup_role(locked)
                        if not artifacts.can_clear_quarantine(locked, artifact):
                            continue
                    storage.clear_quarantine(artifact, size, digest)
                    with locked.begin():
                        artifacts.use_quarantine_cleanup_role(locked)
                        artifacts.mark_quarantine_cleared(locked, artifact)
            except AppError:
                result.retry_needed += 1
                continue
            result.confirmed += 1
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Remove verified redundant copies.")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--after", type=UUID, help="Continue at the prior next_after value.")
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error("--limit must be between 1 and 100")

    try:
        settings = Settings()
    except ValidationError:
        print("Quarantine cleanup configuration is invalid.")
        return 1
    if settings.database_url is None:
        print("DATABASE_URL must identify the quarantine maintenance login.")
        return 1

    engine = build_engine(settings.database_url.get_secret_value())
    try:
        with Session(engine) as db:
            result = reconcile_quarantine(
                db, settings, apply=args.apply, limit=args.limit, after=args.after
            )
    except (AppError, SQLAlchemyError):
        print(
            "Quarantine cleanup could not complete. Check database and storage access, then retry."
        )
        return 1
    finally:
        engine.dispose()
    print(json.dumps({"applied": args.apply, **asdict(result)}))
    return int(result.retry_needed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
