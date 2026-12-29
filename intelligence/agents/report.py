"""A08: assemble a report from stored subjects. It writes no clinical statement of its own."""

from typing import Any
from uuid import UUID, uuid4

from intelligence.contracts.build import record
from intelligence.orchestration.graph.runner import WorkflowOutcome
from vaidya_contracts.models import ClinicalReport

DISCLAIMER = (
    "Research and educational use only. Not a validated diagnostic system or an approved medical "
    "device. Every finding is unreviewed until a clinician reviewer approves it."
)
VERSION = "0.1.0"


def _allowed(outcome: WorkflowOutcome) -> set[str]:
    return {
        str(subject)
        for decision in outcome.context.get("decisions", [])
        if decision["decision"] == "ALLOW_FOR_REVIEW"
        for subject in decision["subject_ids"]
    }


def _value(o: dict[str, Any]) -> str:
    if o["readability"] == "UNREADABLE":
        return "unreadable"
    if o["quantity"]:
        return f"{o['quantity']['value']} {o['quantity']['unit']}"
    return str(o["text_value"] or "no value recorded")


def _line(o: dict[str, Any]) -> str:
    """Readability, reference range and limitations travel with every printed value."""
    text = f"- {o['label']}: {_value(o)} ({o['assertion']})"
    if o["readability"] != "READABLE":
        text += f" [{o['readability']}: verify against the source]"
    q = o["quantity"]
    if q and (q.get("reference_low") is not None or q.get("reference_high") is not None):
        text += f" [reference {q.get('reference_low')} to {q.get('reference_high')}]"
    if o["limitations"]:
        text += f" [{', '.join(x['code'] for x in o['limitations'])}]"
    return text


def assemble_report(outcome: WorkflowOutcome, title: str) -> ClinicalReport:
    """Only subjects the safety gate allowed appear; withheld ones are counted, not restated."""
    ctx, allowed = outcome.context, _allowed(outcome)
    observations = [o for o in ctx["observations"] if o["id"] in allowed]
    claims = [c for c in ctx["claims"] if c["id"] in allowed]
    sections = [
        {
            "heading": "Observations",
            "body": "\n".join(_line(o) for o in observations),
            "observation_ids": [o["id"] for o in observations],
            "claim_ids": [],
            "citations": [],
        },
        {
            "heading": "Claims",
            "body": "\n".join(f"- {c['text']} [{c['verification_status']}]" for c in claims),
            "observation_ids": [],
            "claim_ids": [c["id"] for c in claims],
            "citations": [
                x for c in claims for x in c["citations"] if x["integrity_status"] == "VALID"
            ],
        },
    ]
    sections = [s for s in sections if s["body"]]
    withheld = len(ctx["observations"]) + len(ctx["claims"]) - len(observations) - len(claims)
    limitations = [{"code": "UNREVIEWED", "message": "No clinician has reviewed this report."}]
    if withheld:
        limitations.append(
            {
                "code": "ITEMS_WITHHELD",
                "message": f"{withheld} item(s) were withheld by the safety gate.",
            }
        )
    run = outcome.run
    return record(
        ClinicalReport,
        run,
        "A08",
        VERSION,
        artifacts=[],
        parents=[run.id],
        report_series_id=uuid4(),
        version=1,
        supersedes_report_id=None,
        title=title,
        sections=sections,
        unresolved_contradiction_ids=[UUID(c["id"]) for c in ctx["contradictions"]],
        review_status="UNREVIEWED",
        review_record_id=None,
        disclaimer=DISCLAIMER,
        export_artifact_ids=[],
        execution_mode=run.execution_mode,
        limitations=limitations,
        requires_review=True,
    )
