"""Replay platform tombstones and holds into an offline restored workspace."""

import argparse
import json
import os
from contextlib import closing
from dataclasses import asdict, dataclass
from uuid import UUID

from pydantic import SecretStr, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.database import build_engine
from app.repositories import erasure
from app.repositories import retention_replay as repository
from app.repositories.audit import record_event
from app.services.object_storage import ObjectStorage
from app.services.retention import run_sweep


class ReplayConflict(RuntimeError):
    """The restore input and the authoritative replay source disagree."""


@dataclass(frozen=True)
class ReplayResult:
    cases_queued: int
    artifacts_queued: int
    case_holds: int
    missing_artifacts_checked: int


def stage_replay(
    source: Session, target: Session, settings: Settings, workspace: UUID, *, apply: bool = False
) -> ReplayResult:
    with source.begin():
        repository.begin_read_only(source)
        source_address = repository.database_address(source)
        erasure.scope_maintenance(source, workspace)
        current = repository.snapshot(source, workspace)
    with target.begin():
        if source_address == repository.database_address(target):
            raise ReplayConflict("Source and restore databases must be different.")
        repository.scope_restore(target, workspace)
        restored = repository.snapshot(target, workspace)
        for case_id, state in restored.cases.items():
            live = current.cases.get(case_id)
            if live is None or (state.requested_at and state.requested_at != live.requested_at):
                raise ReplayConflict("The restore contains a case state absent from the source.")
        for artifact_id, artifact_state in restored.artifacts.items():
            live_artifact = current.artifacts.get(artifact_id)
            if live_artifact is None or live_artifact.case_id != artifact_state.case_id:
                raise ReplayConflict("The restore contains an artifact absent from the source.")
            inherited = current.cases[artifact_state.case_id].requested_at
            if artifact_state.requested_at and artifact_state.requested_at not in (
                live_artifact.requested_at,
                inherited,
            ):
                raise ReplayConflict(
                    "The restore contains an artifact request absent from the source."
                )

        pending_cases = {
            key for key in restored.cases if current.cases[key].requested_at is not None
        }
        pending_artifacts = {
            key: requested
            for key, state in current.artifacts.items()
            if (requested := state.requested_at or current.cases[state.case_id].requested_at)
            is not None
        }
        missing = {
            key
            for key, state in current.artifacts.items()
            if key not in restored.artifacts and key in pending_artifacts
        }
        if missing:
            with closing(ObjectStorage(settings)) as storage:
                for key in missing:
                    if any(
                        storage.has_artifact_history(f"{prefix}/{key}")
                        for prefix in ("accepted", "quarantine")
                    ):
                        raise ReplayConflict(
                            "The restored bucket contains an erased or queued artifact "
                            "without a matching database row. Reconcile the restore pair."
                        )
        if apply:
            for key, old in restored.cases.items():
                live = current.cases[key]
                if key in pending_cases or live.held != old.held:
                    repository.replay_case(target, workspace, key, live)
            for key, when in pending_artifacts.items():
                if key in restored.artifacts:
                    repository.replay_artifact(target, workspace, key, when)
            erasure.scope_maintenance(target, workspace)
            record_event(
                target,
                action="workspace.retention_replayed",
                resource_type="workspace",
                workspace_id=workspace,
                resource_id=workspace,
                outcome="SUCCESS",
            )
        return ReplayResult(
            cases_queued=len(pending_cases),
            artifacts_queued=len(restored.artifacts.keys() & pending_artifacts.keys()),
            case_holds=sum(current.cases[key].held for key in restored.cases),
            missing_artifacts_checked=len(missing),
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=UUID)
    parser.add_argument("--apply", action="store_true", help="Stage and drain the offline restore.")
    parser.add_argument("--max-batches", type=int, default=25)
    args = parser.parse_args()
    if not 1 <= args.max_batches <= 1000:
        parser.error("--max-batches must be between 1 and 1000.")
    try:
        settings = Settings()
        source_url = os.environ.get("RETENTION_SOURCE_DATABASE_URL")
        source_settings = Settings(database_url=SecretStr(source_url) if source_url else None)
    except ValidationError:
        print("Retention replay configuration is invalid.")
        return 1
    if not settings.database_url or not source_settings.database_url:
        print(
            "Set DATABASE_URL for the offline restore and RETENTION_SOURCE_DATABASE_URL for its newer source."
        )
        return 1
    source_engine = build_engine(source_settings.database_url.get_secret_value())
    target_engine = build_engine(settings.database_url.get_secret_value())
    try:
        with Session(source_engine) as source, Session(target_engine) as target:
            preview = stage_replay(source, target, settings, args.workspace, apply=args.apply)
            print(json.dumps({"applied": args.apply, **asdict(preview)}))
            if args.apply:
                sweep = run_sweep(target, settings, args.workspace, max_batches=args.max_batches)
                print(json.dumps(asdict(sweep)))
                return int(not sweep.drained)
    except ReplayConflict as exc:
        print(str(exc))
        return 1
    except (AppError, SQLAlchemyError):
        print("Retention replay failed. Keep the restored environment offline and retry.")
        return 1
    finally:
        source_engine.dispose()
        target_engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
