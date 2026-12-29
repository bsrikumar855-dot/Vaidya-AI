"""Versioned prompt files. Untrusted text enters only as escaped JSON inside a data block."""

import json
from importlib.resources import files
from typing import Any


def load(name: str) -> str:
    """name includes the version, for example "verification.v1"."""
    return files("intelligence.prompts").joinpath(f"{name}.md").read_text("utf-8")


def data_block(payload: dict[str, Any]) -> str:
    # "<" is escaped so that no passage can close the block.
    body = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    return f"<untrusted_data>\n{body}\n</untrusted_data>"
