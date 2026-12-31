# Technology Stack

Checked on 2026-12-29 against PyPI and npm. Meanings:

- **Installed**: in a manifest and lock file. The lock files are authoritative for versions.
- **Selected**: decided, added when first used.
- **Proposed**: needs evaluation or an owner decision.
- **Deferred**: not needed for V1.

For everything not installed, only registry metadata (version, Python requirement, wheel presence, licence) was read. **Nobody has installed these packages together**; treat co-installation as unverified.

## Runtimes

| Runtime | Version | Reason |
| --- | --- | --- |
| Python | 3.11 | Every current candidate's metadata admits 3.11. Pinned `>=3.11,<3.12` |
| Node.js | 22 or later | Next.js 16 requires 20.9 or later |
| TypeScript | 6.0.x | 7.x is current, but typescript-eslint 8.79 supports only `<6.1` |

## Installed

| Area | Packages (resolved version) |
| --- | --- |
| Backend | FastAPI 0.170.1, Pydantic 2.14.4, pydantic-settings 2.16.4, SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg 3.3.11, redis 8.2.1, HTTPX 0.29.0, Uvicorn 0.58.0 |
| OIDC token validation | PyJWT (MIT), with cryptography (Apache-2.0 or BSD-3-Clause) |
| Intelligence | pypdfium2 5.16.1 (BSD-3-Clause, Apache-2.0), rapidocr-onnxruntime 1.4.4 (Apache-2.0; bundled model weights not reviewed), ONNX Runtime 1.32.0 (MIT), Pillow 13.0.0 (MIT-CMU), NumPy 2.4.6 (BSD), pydicom 3.0.2 (MIT), HTTPX (BSD-3-Clause), LangGraph 1.3.6 (MIT), defusedxml 0.7.1 (PSF-2.0), FastEmbed 0.10.0 (Apache-2.0; no model downloaded), qdrant-client 1.21.0 (Apache-2.0; in-memory mode tested, no server), ReportLab 4.5.1 (BSD, tests and synthetic data only) |
| Contracts and registry | jsonschema 4.26.0, PyYAML 6.0.5, datamodel-code-generator 0.118.0, json-schema-to-typescript 17.0.2, Ajv 8.21.0, ajv-formats 3.0.1 |
| Platform API client | openapi-typescript 7.13.0 and openapi-fetch 0.15.0 (MIT), TypeScript 5.9.3 for generation only (Apache-2.0), and oasdiff 1.18.6 for CI compatibility checks (Apache-2.0) |
| Quality | pytest 9.2.0, Ruff 0.17.8, mypy 2.5.0, Bandit 1.9.4, pip-audit 2.10.1, detect-secrets, Vitest 5.1.2, TypeScript 6.0.3 |
| Frontend | See `frontend/package.json`. Baseline: Next.js 16.5.3, React 19, Tailwind CSS 4.3 |
| Frontend accessibility tests | axe-core 4.14.1, MPL-2.0 |
| Artifact transport | boto3 1.45.9, Apache-2.0. python-multipart 0.0.37, Apache-2.0 |
| Containers | See `docker-compose.yml`: PostgreSQL 17, Redis 8, Qdrant, SeaweedFS, optional Keycloak |

The Qdrant server and qdrant-client minor versions should match.

## Selected, not installed

| Package | Metadata | For |
| --- | --- | --- |
| Celery 5.7.0 | Python ≥3.10, BSD-3-Clause | Jobs ([ADR-0008](../decisions/ADR-0008-asynchronous-jobs.md)) |
| OpenTelemetry SDK 1.46.2 | Python ≥3.10, Apache-2.0 | E24 |
| prometheus-client 0.27.0 | Python ≥3.10, Apache-2.0 and BSD-2-Clause | Metrics |
| TanStack Query 5.109.0, Zustand 5.1.1 | MIT | Client data and UI state |
| @xyflow/react 13.1.0, Cytoscape.js 3.35.1, Recharts 3.11.3 | MIT | Workflow, evidence graph and charts |
| PDF.js (pdfjs-dist) 6.5.438 | Apache-2.0 | Document viewer |
| Cornerstone3D (@cornerstonejs/core) 5.29.8 | MIT | Imaging viewer |
| Radix UI 1.10.1, Motion 15.0.3 | MIT | Primitives and transitions |
| Playwright 1.66.1 | — | End-to-end tests |

## Proposed

| Package | Metadata | What must be settled |
| --- | --- | --- |
| **PyMuPDF 2.3** | **AGPL-3.0 or commercial** | Owner's licensing decision. Do not add before it |
| Docling 2.159.2 | Python ≥3.10, MIT | Quality on reports; licences of the models it downloads |
| PaddleOCR 3.8.0, PaddlePaddle 3.3.1 | Apache-2.0 | Runs beside PyTorch? Isolate if not |
| medspaCy 1.3.1 | MIT, **no wheel**; on Python 3.11 it requires `spacy<3.8` | Source build, and conflict between old spaCy and current packages |
| scispaCy 0.6.2 | Python ≥3.9,<3.13, Apache-2.0; `spacy>=3.7,<3.9` | Only spaCy 3.7.x satisfies this and medspaCy on Python 3.11 |
| PyTorch 2.16.0, MONAI 1.6.2 | Python ≥3.11 / ≥3.10, Apache-2.0 | CPU and CUDA builds; image size |
| TorchXRayVision 1.5.7 | Apache-2.0 code | Weight and training-data terms are separate and unverified |
| sentence-transformers 6.3.0, Transformers 5.27.1 | Apache-2.0 | Chosen embedding and reranker models need their own licence check |
| presidio-analyzer 2.2.366 | Python ≥3.11,<3.15, MIT | Recall on clinical text |
| Langfuse 5.3.0 | Python ≥3.11,<4, MIT | Payload redaction; self-hosting |
| GSAP 3.15.1 | Custom "no charge" licence, not OSI-approved | Whether Motion alone is enough |
| Keycloak 26.8 | Docker Hub image exists | Realm design; exercised only as an optional profile |
| Groq, Gemini and OpenAI adapters | — | Data policy, region, cost |

The spaCy constraint is the clearest known conflict: if medspaCy cannot share an environment with the rest, E04 gets its own worker image or implements the ConText rules directly.

## Deferred

Neo4j, Kubernetes, MedSAM (V2), CT and MRI models (V2), dermatology and pathology models (V3), speech and multilingual models (V3), load-testing tool choice.

## Rejected

**MinIO**: community project archived and images removed from Docker Hub ([ADR-0019](../decisions/ADR-0019-object-storage.md)).

## Adding a dependency

State the requirement it serves, check licence and Python 3.11 support, add it to the narrowest package, update the lock and move its row here. Copyleft or custom licences need the owner's approval.
