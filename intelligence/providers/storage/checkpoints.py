"""Checkpoint stores for tests and local runs. The platform supplies a durable one.

Checkpoints contain clinical content: protect them like the records they were built from.
"""

import copy
import json
import os
import tempfile
from pathlib import Path
from typing import Any
from uuid import UUID


class MemoryCheckpointStore:
    def __init__(self) -> None:
        self._items: dict[tuple[UUID, UUID], dict[str, Any]] = {}

    def save(self, workspace_id: UUID, run_id: UUID, checkpoint: dict[str, Any]) -> None:
        self._items[(workspace_id, run_id)] = copy.deepcopy(checkpoint)

    def load(self, workspace_id: UUID, run_id: UUID) -> dict[str, Any] | None:
        return copy.deepcopy(self._items.get((workspace_id, run_id)))


class JsonFileCheckpointStore:
    """One file per run under <root>/<workspace>/, replaced atomically and readable by the owner."""

    def __init__(self, root: str | Path) -> None:
        self._root = Path(root)

    def _path(self, workspace_id: UUID, run_id: UUID) -> Path:
        # UUID() again so that no caller-supplied string can become a path.
        return self._root / str(UUID(str(workspace_id))) / f"{UUID(str(run_id))}.json"

    def save(self, workspace_id: UUID, run_id: UUID, checkpoint: dict[str, Any]) -> None:
        path = self._path(workspace_id, run_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(checkpoint, stream, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)

    def load(self, workspace_id: UUID, run_id: UUID) -> dict[str, Any] | None:
        try:
            data = json.loads(self._path(workspace_id, run_id).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except ValueError:
            return {}  # unreadable: the runner rejects it
        return data if isinstance(data, dict) else {}
