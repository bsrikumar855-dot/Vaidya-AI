"""Process queued platform erasures and optional quarantine expiry for one workspace."""

import argparse
import json
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import timedelta
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.database import build_engine
from app.database.models import utcnow
from app.repositories import erasure
from app.repositories.audit import record_event
from app.repositories.case_locks import CaseStorageBusy, case_storage_session
from app.services.object_storage import ObjectStorage


@dataclass
class RetentionResult:
    artifacts_selected: int
    cases_selected: int
    artifacts_erased: int = 0
    cases_erased: int = 0
    retry_needed: int = 0
    next_after: UUID | None = None
    more_cases: bool = False


def run_retention(
    db: Session,
    settings: Settings,
    workspace: UUID,
    *,
    apply: bool = False,
    limit: int = 25,
    quarantine_days: int | None = None,
    after: UUID | None = None,
) -> RetentionResult:
    if not 1 <= limit <= 100 or (quarantine_days is not None and not 7 <= quarantine_days <= 36500):
        raise ValueError("Use a batch size of 1-100 and an optional expiry of 7-36500 days.")
    cutoff = None if quarantine_days is None else utcnow() - timedelta(days=quarantine_days)
    with db.begin():
        erasure.scope_maintenance(db, workspace)
        candidates = erasure.artifact_batch(db, workspace, cutoff, limit + 1, after)
        cases = erasure.case_batch(db, workspace, limit)
    batch = candidates[:limit]
    result = RetentionResult(
        artifacts_selected=len(batch),
        cases_selected=len(cases),
        next_after=batch[-1][0] if len(candidates) > limit else None,
    )
    if not apply:
        return result

    if batch:
        with closing(ObjectStorage(settings)) as storage:
            for artifact_id, case_id in batch:
                try:
                    with case_storage_session(db, case_id) as locked:
                        with locked.begin():
                            erasure.scope_maintenance(locked, workspace)
                            new_request = erasure.mark_artifact_requested(
                                locked, workspace, artifact_id, cutoff
                            )
                            if new_request is None:
                                continue
                            if new_request:
                                record_event(
                                    locked,
                                    action="artifact.erasure_requested",
                                    resource_type="artifact",
                                    outcome="SUCCESS",
                                    workspace_id=workspace,
                                    case_id=case_id,
                                    resource_id=artifact_id,
                                )
                        # Either prefix can hold bytes if an upload failed after promotion.
                        storage.erase_artifact_key(f"quarantine/{artifact_id}")
                        storage.erase_artifact_key(f"accepted/{artifact_id}")
                        with locked.begin():
                            erasure.scope_maintenance(locked, workspace)
                            erasure.finish_artifact(locked, workspace, artifact_id)
                            record_event(
                                locked,
                                action="artifact.erased",
                                resource_type="artifact",
                                outcome="SUCCESS",
                                workspace_id=workspace,
                                case_id=case_id,
                                resource_id=artifact_id,
                            )
                except AppError:
                    result.retry_needed += 1
                    continue
                result.artifacts_erased += 1

    # Pick up cases that became ready after the artifact batch finished.
    with db.begin():
        erasure.scope_maintenance(db, workspace)
        cases = erasure.case_batch(db, workspace, limit + 1)
    result.more_cases = len(cases) > limit
    for case_id in cases[:limit]:
        try:
            with case_storage_session(db, case_id) as locked, locked.begin():
                erasure.scope_maintenance(locked, workspace)
                if erasure.finish_case(locked, workspace, case_id):
                    record_event(
                        locked,
                        action="case.erased",
                        resource_type="case",
                        outcome="SUCCESS",
                        workspace_id=workspace,
                        case_id=case_id,
                        resource_id=case_id,
                    )
                    result.cases_erased += 1
        except CaseStorageBusy:
            result.retry_needed += 1
    return result


@dataclass
class SweepResult:
    batches: int = 0
    artifacts_erased: int = 0
    cases_erased: int = 0
    retry_needed: int = 0
    drained: bool = False


def run_sweep(
    db: Session,
    settings: Settings,
    workspace: UUID,
    *,
    limit: int = 25,
    quarantine_days: int | None = None,
    max_batches: int = 25,
) -> SweepResult:
    if not 1 <= max_batches <= 1000:
        raise ValueError("Use a batch count of 1-1000.")
    sweep = SweepResult()
    after = None
    for _ in range(max_batches):
        batch = run_retention(
            db,
            settings,
            workspace,
            apply=True,
            limit=limit,
            quarantine_days=quarantine_days,
            after=after,
        )
        sweep.batches += 1
        sweep.artifacts_erased += batch.artifacts_erased
        sweep.cases_erased += batch.cases_erased
        sweep.retry_needed += batch.retry_needed
        after = batch.next_after
        if after is None and (not batch.more_cases or batch.retry_needed):
            sweep.drained = sweep.retry_needed == 0
            break
    return sweep


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=UUID, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--quarantine-days", type=int)
    parser.add_argument("--after", type=UUID)
    parser.add_argument("--sweep", action="store_true", help="Process a bounded set of batches.")
    parser.add_argument("--max-batches", type=int, default=25)
    args = parser.parse_args()
    if not 1 <= args.limit <= 100 or (
        args.quarantine_days is not None and not 7 <= args.quarantine_days <= 36500
    ):
        parser.error("Use a batch size of 1-100 and an optional expiry of 7-36500 days.")
    if not 1 <= args.max_batches <= 1000:
        parser.error("--max-batches must be between 1 and 1000.")
    if args.sweep and (not args.apply or args.after is not None):
        parser.error("--sweep requires --apply and begins without --after.")
    try:
        settings = Settings()
    except ValidationError:
        print("Retention configuration is invalid.")
        return 1
    if settings.database_url is None:
        print("DATABASE_URL must identify the erasure maintenance login.")
        return 1
    engine = build_engine(settings.database_url.get_secret_value())
    try:
        with Session(engine) as db:
            if args.sweep:
                sweep = run_sweep(
                    db,
                    settings,
                    args.workspace,
                    limit=args.limit,
                    quarantine_days=args.quarantine_days,
                    max_batches=args.max_batches,
                )
                print(json.dumps({"applied": True, **asdict(sweep)}))
                return int(not sweep.drained)
            result = run_retention(
                db,
                settings,
                args.workspace,
                apply=args.apply,
                limit=args.limit,
                quarantine_days=args.quarantine_days,
                after=args.after,
            )
    except (AppError, SQLAlchemyError):
        print("Retention could not complete. Check database and storage access, then retry.")
        return 1
    finally:
        engine.dispose()
    print(json.dumps({"applied": args.apply, **asdict(result)}, default=str))
    return int(result.retry_needed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
