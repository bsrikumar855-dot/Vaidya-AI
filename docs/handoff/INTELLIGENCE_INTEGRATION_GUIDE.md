# Intelligence integration guide (for the platform division)

Contract version 1.0.0; no shared schema changed. Status and limits: [implementation status](../development/CLAUDE_IMPLEMENTATION_STATUS.md).

## Entry point

```python
from intelligence.facade import Intelligence
from intelligence.contracts.services import Services

intel = Intelligence(Services(artifacts=store, evidence=evidence, emit=publish))
result = intel.run(engine_request)  # one engine operation -> EngineResult
done = intel.analyze(analysis_request)  # workflow -> WorkflowOutcome
intel.cancel(job_id)  # stops before the next step
report = intel.report(done, title="...")  # ClinicalReport, always UNREVIEWED
intel.engine_readiness()  # {engine: {operation: {ready, reasons}}}
```

`analyze` blocks: call it from a worker. Cancellation is in-process memory, so the worker that runs a job must receive the cancel.

## What the platform must supply

| Port | Contract (`intelligence/contracts/services.py`) | Without it |
| --- | --- | --- |
| `artifacts` | `get(workspace_id, artifact_id) -> (Artifact, bytes)`; **must authorize the case** | Artifact engines refuse |
| `evidence` | `EvidenceStore` over PostgreSQL | Retrieval and verification refuse |
| `generator`, `verifier` | `create_provider("groq"\|"gemini"\|"openai"\|"local", model)`; two different models | Claim workflows abstain or stay `UNVERIFIED` |
| `embedder`, `reranker` | `intelligence/providers/embeddings` | Retrieval is sparse only and says so |
| `literature` | `default_connectors()` | Research unavailable |
| `model_client` | `intelligence/providers/storage/model_client.py` | Imaging abstains |
| `emit` | `("job_event", JobEvent dict)` for Server-Sent Events | Events are still returned in the outcome |

External providers additionally need `allow_external_providers=True` and `data_classification` of `SYNTHETIC` or `DEIDENTIFIED`. No policy for real data exists (blocker B-08).

## Results

`WorkflowOutcome` holds `run` (WorkflowRun with final `JobState`), `events`, `agent_runs`, `results` (EngineResult list), `step_log` and `context` (`observations`, `claims`, `verifications`, `contradictions`, `evidence`, `decisions`). Persist only what `decisions` allows for display as findings. Every finding is unreviewed.

| Analysis type | Workflow | Needs | Outcome without models |
| --- | --- | --- | --- |
| DOCUMENT | WF-04 | artifacts | Runs (deterministic and OCR) |
| IMAGE | WF-06 | artifacts, model service | ABSTAINED |
| CLAIM_VERIFICATION | WF-09 | evidence, generator, verifier | ABSTAINED |
| RESEARCH | WF-08 | evidence | Sparse retrieval only |
| TIMELINE, MULTIMODAL | WF-12, WF-11 | `inputs["observations"]` | Runs |
| EVIDENCE_GRAPH | WF-13 | `inputs` records | Runs |

Errors are `EngineError` objects with codes from the contract; unimplemented operations answer `NOT_IMPLEMENTED`.

## Changes on 2026-12-31

E23 needs `execution_mode: "LIVE"`. E02 `redact` returns a DICOM derivative with metadata cleared (pixels and UIDs unchanged; treat it as `UNCLASSIFIED`). `knowledge.pipelines.refresh` needs a persistent result store from the platform.

## Synthetic example and tests

`intelligence/tests/test_workflows.py` shows each call with synthetic inputs and scripted model doubles (not inference). Run:

```bash
uv run pytest -q intelligence/tests model-service/tests
```

## Requests to the platform

- Capabilities report engines as `PARTIAL` and `available: false`, with a reason text that says "not implemented". Use `engine_readiness()` and reword it.
- The backend image now depends on `vaidya-intelligence`; OCR and orchestration extras (`documents`, `orchestration`) are needed only in the worker.
- `model-service` needs `onnxruntime`, `numpy` and `pillow` declared before real inference can run in its image.
