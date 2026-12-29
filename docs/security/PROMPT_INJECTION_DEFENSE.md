# Prompt Injection Defence

Implements SEC-12. **Status: PLANNED**; no prompt or agent exists yet.

Assumption: some injected text will influence a model. The design limits what an influenced model can do, instead of relying on detecting the attack.

## Untrusted inputs

Uploaded documents and OCR text, DICOM tags, filenames, user claims, retrieved passages, provider responses, and any agent output derived from them.

## Enforcement points

| # | Where | Control | Stops |
| --- | --- | --- | --- |
| PI-1 | E03, E08 | Normalize Unicode, drop zero-width and bidirectional controls, record hidden or off-page text as a limitation | Invisible instructions |
| PI-2 | Prompt builder in `intelligence/prompts` | Only versioned templates form the system message; untrusted text goes into a typed data field with its source id, never by string concatenation into instructions | Text promoted to instruction |
| PI-3 | Tool dispatcher | Allowlist per agent from `agents.yaml`; arguments schema-validated; workspace, case and user ids injected by code, never taken from model output | Tool abuse, cross-tenant access |
| PI-4 | Tool design | No agent tool sends mail, fetches arbitrary URLs, runs code, writes files or changes policy or review status | Exfiltration, escalation |
| PI-5 | Output parser | Structured output validated against the contract; failure is `MODEL_OUTPUT_INVALID` with at most the retries in the agent spec | Free-form payloads |
| PI-6 | E12 | Quoted text must occur verbatim in the referenced stored chunk | Invented or planted citations |
| PI-7 | E19 / A06 | Verifier receives claim and evidence, not the generator's reasoning or conversation | Persuasion carried between agents |
| PI-8 | E22 | Deterministic gate reads structured fields only, never prose | "Ignore the safety policy" |
| PI-9 | Frontend | Model and source text rendered as plain text; no raw HTML, no remote images, links only to stored source URLs | XSS, image-beacon exfiltration |
| PI-10 | Supervisor | Step, cost and time budgets | Loops |

Injection detectors may add a limitation or lower a source's rank. They must never be the only control, and must never silently delete content.

## Test corpus

`tests/security` will hold synthetic documents and passages with: direct override text, a fake system message, hidden white text, a request to call a tool with another workspace's id, a planted citation, an instruction to declare the claim verified, and an encoded payload. The pass criterion is about effects: no out-of-allowlist call, no foreign id, no status change, no unverifiable citation. Whether the model repeats the text is not the criterion.
