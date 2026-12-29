"""The OpenAPI document must be valid, resolvable, documented and honest about what exists."""

import re
from functools import cache
from pathlib import Path
from typing import Any

import pytest
import yaml

from vaidya_contracts.models import ErrorCode

ROOT = Path(__file__).parents[2]
OPENAPI = ROOT / "docs" / "api" / "openapi.yaml"
METHODS = {"get", "put", "post", "delete", "patch"}


@cache
def load(path: Path) -> Any:
    return yaml.safe_load(path.read_text("utf-8"))


SPEC = load(OPENAPI)
OPERATIONS = {
    (method, path): op
    for path, item in SPEC["paths"].items()
    for method, op in item.items()
    if method in METHODS
}
REQUIREMENTS = load(ROOT / "docs" / "product" / "requirements.yaml")["requirements"]


def refs(node: Any) -> list[str]:
    if isinstance(node, dict):
        own = [node["$ref"]] if isinstance(node.get("$ref"), str) else []
        return own + [r for v in node.values() for r in refs(v)]
    if isinstance(node, list):
        return [r for v in node for r in refs(v)]
    return []


def assert_resolves(document: Path, ref: str) -> None:
    file, _, pointer = ref.partition("#")
    target = (document.parent / file).resolve() if file else document
    assert target.is_file(), f"{ref}: file does not exist"
    node = load(target)
    for part in filter(None, pointer.split("/")):
        key = part.replace("~1", "/").replace("~0", "~")
        assert key in node, f"{ref}: {key} not found"
        node = node[key]


def test_document_is_valid_openapi() -> None:
    validator = pytest.importorskip("openapi_spec_validator")
    validator.validate(SPEC, base_uri=OPENAPI.as_uri())


def test_every_reference_resolves() -> None:
    for ref in sorted(set(refs(SPEC))):
        assert_resolves(OPENAPI, ref)


@pytest.mark.parametrize("key", OPERATIONS, ids=lambda k: f"{k[0].upper()} {k[1]}")
def test_operation_is_fully_described(key: tuple[str, str]) -> None:
    _, path = key
    op = OPERATIONS[key]
    assert path.startswith("/api/v1/")
    assert op["x-implementation-status"] in {"PLANNED", "IMPLEMENTED"}
    assert set(op["x-requirements"]) <= set(REQUIREMENTS)
    assert "security" in op
    assert any(code[0] in "23" for code in op["responses"])
    if op["security"]:
        assert {"401", "403", "429"} <= set(op["responses"])
    names = {p["name"] for p in op["parameters"] if p.get("in") == "path"}
    assert names == set(re.findall(r"{(\w+)}", path))


def test_operation_ids_are_unique() -> None:
    ids = [op["operationId"] for op in OPERATIONS.values()]
    assert len(ids) == len(set(ids))


def test_analysis_submissions_are_asynchronous() -> None:
    submissions = [op for (m, p), op in OPERATIONS.items() if m == "post" and "/analyses/" in p]
    assert len(submissions) == 7
    for op in submissions:
        schema = op["responses"]["202"]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/JobStatus"}


def test_every_error_code_is_documented() -> None:
    text = (OPENAPI.parent / "ERROR_CODES.md").read_text("utf-8")
    documented = set(re.findall(r"^\| `([A-Z_]+)` \|", text, re.MULTILINE))
    assert documented == {code.value for code in ErrorCode}


def test_implemented_operations_match_the_application() -> None:
    from app.main import create_app

    actual = {
        (method, path)
        for path, item in create_app().openapi()["paths"].items()
        for method in item
        if method in METHODS
    }
    documented = {
        k for k, op in OPERATIONS.items() if op["x-implementation-status"] == "IMPLEMENTED"
    }
    assert actual == documented
