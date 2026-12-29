# User Personas

These are design hypotheses taken from the brief, not the result of user research. Validate them with real users before V1 design is frozen.

| Persona | Role in product | Goal | Needs most | Main risk to design against |
| --- | --- | --- | --- | --- |
| Clinical researcher | `researcher` | Extract and compare data across de-identified cases | Source spans, units, export | Trusting an extracted value that was misread |
| Clinician reviewer | `clinician_reviewer` | Judge findings quickly and safely | Evidence next to the claim, limitations, fast correction | Approving by habit (automation bias) |
| Medical educator or student | `viewer` or `researcher` | Learn how evidence supports or refutes a claim | Plain explanations, contradictions, citations | Mistaking teaching material for clinical advice |
| Medical AI engineer | `researcher` | Inspect runs and compare model versions | Traces, versions, evaluation results | Reading fixture output as performance |
| Workspace owner | `owner` | Decide who and what has access | Roles, provider policy, audit | Sending data to a provider without meaning to |
| Workspace administrator | `admin` | Keep members and capabilities in order | Clear availability states | Enabling an unverified model |

Patients are **not** a persona: the product must not address them or be reachable by them as advice.

Roles and permissions: [AUTHORIZATION_MATRIX.md](../security/AUTHORIZATION_MATRIX.md).

## Shared context

Desktop-first work in long sessions with dense data, often in dim rooms for imaging, which is why both themes and keyboard use matter. Mobile is for checking status and reading, not for reviewing images.
