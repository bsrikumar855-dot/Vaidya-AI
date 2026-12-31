"""TEST-001: the synthetic datasets match their manifests and contain only invented people."""

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from datasets.synthetic import generate as clinical
from datasets.synthetic import retrieval

MANIFESTS = Path(__file__).parents[2] / "datasets/manifests"
IDENTIFIER_FORMS = {
    "MRN": r"SYN-\d{6}",
    "PHONE": r"555-\d{3}-\d{4}",  # 555 is not an assigned area code
    "EMAIL": r"[a-z]+\.\d{2}@example\.invalid",  # .invalid is reserved and cannot resolve
    "DATE_OF_BIRTH": r"\d{4}-\d{2}-\d{2}",
    "NAME": rf"(?:{'|'.join(clinical.FIRST)}) (?:{'|'.join(clinical.LAST)})",
}


def manifest(name: str) -> dict[str, Any]:
    return yaml.safe_load((MANIFESTS / name).read_text())


@pytest.fixture(scope="module")
def generated(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    record = manifest("synthetic-clinical-v1.yaml")
    out = tmp_path_factory.mktemp("synthetic")
    return out, clinical.generate(out, record["seed"], record["count"])


def test_clinical_manifest_records_generator_seed_and_hashes(
    generated: tuple[Path, dict[str, Any]],
) -> None:
    record, (out, truth) = manifest("synthetic-clinical-v1.yaml"), generated
    assert Path(clinical.__file__).as_posix().endswith(record["generator"])
    assert (record["seed"], record["version"]) == (
        clinical.DEFAULT_SEED,
        clinical.GENERATOR_VERSION,
    )
    assert len(truth["documents"]) == record["documents"]
    for document in truth["documents"]:
        assert (
            hashlib.sha256((out / document["file"]).read_bytes()).hexdigest() == document["sha256"]
        )
    text_hashes = "".join(
        d["sha256"] for d in truth["documents"] if d["variant"] in ("digital", "text")
    )
    assert hashlib.sha256(text_hashes.encode()).hexdigest() == record["text_files_sha256"]
    # Includes the scanned files, so a different pdfium version can change this one.
    ground_truth = (out / "ground_truth.json").read_bytes()
    assert hashlib.sha256(ground_truth).hexdigest() == record["checksum_sha256"]


def test_every_identifier_is_built_from_invented_parts(
    generated: tuple[Path, dict[str, Any]],
) -> None:
    out, truth = generated
    for document in truth["documents"]:
        for identifier in document["identifiers"]:
            assert re.fullmatch(IDENTIFIER_FORMS[identifier["type"]], identifier["text"])
        if document["kind"] == "note":
            assert clinical.BANNER in (out / document["file"]).read_text()
    assert json.loads((out / "ground_truth.json").read_text())["kind"] == "SYNTHETIC"


def test_retrieval_manifest_matches_the_generator() -> None:
    record = manifest("synthetic-retrieval-v1.yaml")
    data = retrieval.generate(record["seed"])
    assert retrieval.checksum(data) == record["checksum_sha256"]
    assert data == retrieval.generate(record["seed"])
    unanswerable = [q for q in data["queries"] if not q["relevant"]]
    assert (len(data["corpus"]), len(data["queries"]), len(unanswerable)) == (
        record["passages"],
        record["queries"],
        record["unanswerable_queries"],
    )
    assert all(set(q["relevant"]) <= data["corpus"].keys() for q in data["queries"])
