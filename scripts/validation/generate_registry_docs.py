"""Render the engine, agent and model registries into Markdown.

Usage: python scripts/validation/generate_registry_docs.py [--check]
"""

import argparse
import os
from collections.abc import Iterable
from pathlib import Path

from intelligence.registry import AgentSpec, EngineSpec, load_agents, load_engines, load_manifests

ROOT = Path(__file__).resolve().parents[2]
ENGINE_DOC = Path("docs/intelligence/ENGINE_REGISTRY.md")
AGENT_DOC = Path("docs/intelligence/AGENT_REGISTRY.md")
MODEL_DOC = Path("docs/intelligence/MODEL_REGISTRY.md")
BANNER = "<!-- GENERATED from {src} by scripts/validation/generate_registry_docs.py. Do not edit. -->\n\n"
GROUPS = {
    "data_document": "Data and document intelligence",
    "medical_knowledge": "Medical and knowledge intelligence",
    "orchestration_reasoning": "Orchestration and reasoning",
    "trust_safety": "Trust, safety and evaluation",
}

MODEL_DOC_FOOTER = """
## Release scope

- **V1**: chest X-ray classification, document parsing and OCR, clinical NER, retrieval, reranking and entailment.
- **V2**: task-specific CT and MRI models and segmentation. Only MedSAM is named so far.
- **V3**: dermatology, pathology and other imaging. No candidate has been named, so there is no manifest.

General LLMs (Groq, Gemini, OpenAI) are providers, not registered weights. They are configured through provider adapters and selected by E14; each call still records a `ModelReference`.

## From candidate to available

1. Verify the licence of code, weights and training data; set `license.verified` only after the owner accepts it.
2. Record the checkpoint source, version and SHA-256. Never commit weights.
3. Implement preprocessing in the model service and prove parity with the upstream reference.
4. Run the registered evaluation and store an `EvaluationResult` with its limits.
5. Write or update the [model card](../model-cards/README.md).
6. Empty `pending_validation` and set `availability: AVAILABLE`. The schema refuses this step while any earlier fact is missing.

A missing, unverified or mismatching checkpoint yields `MODEL_UNAVAILABLE` or `MODEL_CHECKSUM_MISMATCH`. Another model is never substituted (SAFE-01, FR-1302).
"""


def bullets(items: Iterable[str]) -> str:
    return "".join(f"- {i}\n" for i in items)


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def code(items: Iterable[str]) -> str:
    return ", ".join(f"`{i}`" for i in items) or "none"


def link(target: str, source: Path) -> str:
    return Path(os.path.relpath(ROOT / target, ROOT / source.parent)).as_posix()


def engine_body(e: EngineSpec, level: str) -> str:
    deps = ", ".join((*e.depends_on.engines, *e.depends_on.infrastructure)) or "none"
    out = f"{e.purpose}\n\n"
    out += "| | |\n| --- | --- |\n"
    out += f"| Status | `{e.status.value}`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |\n"
    out += f"| Owner / release | {e.owner} / {e.release.value} |\n"
    out += f"| Requirements | {', '.join(e.requirements)} |\n"
    out += f"| Input | `EngineRequest` referring to {code(e.input)} |\n"
    out += f"| Output | `EngineResult` carrying {code(e.output)} |\n"
    out += f"| Dependencies | {cell(deps)} |\n"
    out += f"| Models | {cell(', '.join(e.models) or 'none (deterministic)')} |\n\n"
    out += f"{level} Operations\n\n" + bullets(f"`{k}`: {v}" for k, v in e.operations.items())
    out += f"\n{level} Responsibilities\n\n" + bullets(e.responsibilities)
    out += f"\n{level} Not responsible for\n\n" + bullets(e.non_responsibilities)
    out += f"\n{level} Workflow\n\n" + "".join(f"{i}. {s}\n" for i, s in enumerate(e.workflow, 1))
    out += f"\n{level} Failure modes\n\n| When | Error code | Rule | Behaviour |\n| --- | --- | --- | --- |\n"
    for f in e.failure_modes:
        out += f"| {cell(f.when)} | `{f.code.value}` | {f.rule or '-'} | {cell(f.then)} |\n"
    for title, items in (
        ("Ready when", e.readiness), ("Security", e.security), ("Safety", e.safety),
        ("Metrics", e.metrics), ("Acceptance criteria", e.acceptance),
    ):  # fmt: skip
        out += f"\n{level} {title}\n\n" + bullets(items)
    return out


def agent_body(a: AgentSpec, level: str) -> str:
    out = f"{a.role} {a.purpose}\n\n| | |\n| --- | --- |\n"
    out += f"| Status | `{a.status.value}`: every run returns `UNAVAILABLE`; no functionality exists |\n"
    out += f"| Owner / release | {a.owner} / {a.release.value} |\n"
    out += f"| Requirements | {', '.join(a.requirements)} |\n"
    out += f"| Engines | {', '.join(a.engines)} |\n"
    out += f"| Input / output | {code(a.input)} / {code(a.output)} |\n"
    out += f"| Allowed tools | {code(a.allowed_tools)} |\n"
    out += f"| Timeout, retries (proposed) | {a.timeout_s} s, {a.max_retries} |\n"
    out += f"| Budget per run (proposed) | {a.budget.max_cost_usd:.2f} USD, {a.budget.max_steps} steps |\n"
    for title, text in (
        ("State", a.state), ("Prompt", a.prompt), ("Routing", a.routing),
        ("On failure", a.failure), ("Human review", a.human_review),
    ):  # fmt: skip
        out += f"| {title} | {cell(text)} |\n"
    for title, items in (
        ("Responsibilities", a.responsibilities), ("Forbidden", a.forbidden_actions),
        ("Evaluation", a.evaluation), ("Acceptance criteria", a.acceptance),
    ):  # fmt: skip
        out += f"\n{level} {title}\n\n" + bullets(items)
    return out


def engine_doc() -> str:
    out = BANNER.format(src="intelligence/registry/engines.yaml") + "# Engine Registry\n\n"
    out += (
        "The 24 logical intelligence engines. They are modules of one package, not 24 services. "
        "Shared lifecycle and failure rules are in [ENGINE_CONTRACTS.md](ENGINE_CONTRACTS.md). "
        "Metrics name what will be measured; none has been measured yet.\n"
    )
    for key, title in GROUPS.items():
        out += f"\n## {title}\n\n| ID | Engine | Release | Status |\n| --- | --- | --- | --- |\n"
        members = [e for e in load_engines() if e.group == key]
        for e in members:
            anchor = f"{e.id} {e.name}".lower().replace(" ", "-")
            out += f"| [{e.id}](#{anchor}) | {e.name} | {e.release.value} | `{e.status.value}` |\n"
        for e in members:
            out += f"\n### {e.id} {e.name}\n\n" + engine_body(e, "####")
    return out


def agent_doc() -> str:
    out = BANNER.format(src="intelligence/registry/agents.yaml") + "# Agent Registry\n\n"
    out += (
        "The eight **runtime** agents of the product. They are unrelated to Claude Code, Codex or "
        "any other development assistant. Interaction rules are in "
        "[AGENT_ORCHESTRATION.md](AGENT_ORCHESTRATION.md). Timeouts, retries and budgets are "
        "proposals that have not been tuned.\n\n"
    )
    out += "| ID | Agent | Engines | Release | Status |\n| --- | --- | --- | --- | --- |\n"
    for a in load_agents():
        out += f"| {a.id} | {a.name} | {', '.join(a.engines)} | {a.release.value} | `{a.status.value}` |\n"
    for a in load_agents():
        out += f"\n## {a.id} {a.name}\n\n" + agent_body(a, "###")
    return out


def model_doc() -> str:
    manifests = load_manifests(ROOT / "model-service/manifests")
    out = BANNER.format(src="model-service/manifests/*.yaml") + "# Model Registry\n\n"
    available = sum(m.availability.value == "AVAILABLE" for m in manifests.values())
    out += (
        f"{available} of {len(manifests)} registered models are available. All entries below are "
        "candidates: nothing has been downloaded or evaluated. Each manifest in "
        "[model-service/manifests](../../model-service/manifests) follows the `ModelManifest` "
        "contract; `null` means not verified.\n\n"
    )
    out += "| Model | Family | Engines | Tasks | Release | Availability | Pending validation |\n"
    out += "| --- | --- | --- | --- | --- | --- | --- |\n"
    for m in manifests.values():
        out += (
            f"| `{m.model_id}` | {cell(m.family)} | {', '.join(e.root for e in m.engine_ids)} | "
            f"{', '.join(m.tasks)} | {m.release.value} | `{m.availability.value}` | "
            f"{', '.join(m.pending_validation)} |\n"
        )
    return out + MODEL_DOC_FOOTER


def readme(title: str, body: str, kind: str, src: str, doc: Path, path: Path) -> str:
    tail = (
        f"\n## Implementing it\n\nThis directory holds no code yet. Replace the not-implemented adapter in "
        f"[intelligence/contracts]({link('intelligence/contracts', path)}) once the readiness conditions and tests exist. "
        f"All {kind} specifications: [{doc.name}]({link(str(doc), path)}).\n"
    )
    return BANNER.format(src=src) + f"# {title}\n\n" + body + tail


def render() -> dict[Path, str]:
    files = {ENGINE_DOC: engine_doc(), AGENT_DOC: agent_doc(), MODEL_DOC: model_doc()}
    for e in load_engines():
        path = Path("intelligence/engines") / e.directory / "README.md"
        src = "intelligence/registry/engines.yaml"
        files[path] = readme(
            f"{e.id} {e.name}", engine_body(e, "##"), "engine", src, ENGINE_DOC, path
        )
    for a in load_agents():
        path = Path("intelligence/agents") / a.directory / "README.md"
        src = "intelligence/registry/agents.yaml"
        files[path] = readme(f"{a.id} {a.name}", agent_body(a, "##"), "agent", src, AGENT_DOC, path)
    return files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    stale = []
    for rel, text in render().items():
        target = ROOT / rel
        if target.exists() and target.read_text("utf-8") == text:
            continue
        stale.append(str(rel))
        if not check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, "utf-8")
    if check and stale:
        print("Stale registry documents, run `make generate`:", *stale, sep="\n  ")
        return 1
    print(f"Registry documents {'are up to date' if check else f'written: {len(stale)}'}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
