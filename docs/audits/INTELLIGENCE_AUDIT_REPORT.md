# Intelligence audit report

2026-12-29. A separate agent that wrote none of the code audited `intelligence/` and `model-service/` and reproduced defects with synthetic input. Models in those reproductions were scripted doubles, so they show what the code fails to stop, not how often a real model does it. **The fixes were not audited again.** They were checked with the auditor's own scripts and with new regression tests.

| # | Severity | Finding | Fix | State |
| --- | --- | --- | --- | --- |
| 1 | High | Decomposition could drop a negation and get the opposite claim supported | Negations and qualifiers must be preserved | Fixed for listed words; rewording is not detected |
| 2 | High | A one-word quote could support a claim | Quotes need three words sharing a term with the claim; a weak objection blocks `SUPPORTED` | Heuristic |
| 3 | High | Unclassified text could reach an external embedder or literature search | Both require `SYNTHETIC` or `DEIDENTIFIED` | Fixed |
| 4 | High | Some negated problems were recorded as present | Added cues | Fixed for the reported forms; rules stay incomplete |
| 5 | High | Common identifier formats survived redaction | Added formats; an unreadable identifier label now blocks redaction | Partly fixed; names without a cue are still missed |
| 6 | High | Reports printed uncertain OCR values as firm | Readability, range and limitations on every line | Fixed |
| 7 | High | A last step over budget was not stopped | Budget checked before the safety gate | Fixed |
| 8 | High | Platform cancellation was ignored or lost | Both signals honoured and rechecked | Fixed within one process |
| 9 | High | Re-ingesting a retracted source cleared the retraction | Retraction is sticky across versions | Fixed |
| 10 | Medium | Conflicting text results reported as agreeing | Text values compared | Fixed |
| 11 | Medium | A fixture verification could pass the safety gate | Verification must be `LIVE` | Fixed |
| 12 | Medium | Dosing advice passed claim generation | Pattern in generation and safety gate | Heuristic |
| 13 | Medium | Malformed input raised unhandled exceptions | Engines return an explicit failure | Fixed |
| 14 | Medium | Lab parsing produced infinite values and read doses as results | Rejected | Fixed |
| 15 | Medium | Fixture records could become live output | Rejected | Fixed |

The auditor found no leak across cases, and found the citation checks, external-model gate, unit factors and model manifest gating sound (the last four by reading only).

## Re-audit of 2026-12-31

An agent that wrote none of the code audited the changes since `develop`. Seven findings, fixed in `a51505d`; the fixes were tested but not audited again.

| Severity | Finding | Fix |
| --- | --- | --- |
| High | Names survived DICOM redaction in unknown-type, file-meta and padding elements | Unneeded binary and file-meta elements are removed |
| High | Surnames such as `McDonald` were half redacted | Name patterns accept inner capitals, apostrophes and accents |
| High | A cited answer could present a contradicting passage as support | Sentence withheld |
| Medium | A cited answer accepted fixture and advice claims | Both withheld; the function still does not call the E22 gate |
| Medium | The DICOM test called only a helper | Now runs E02 end to end |
| Low | An estimated cost for a lost call was reported as spend | Held as a budget reservation |
| Low | Evaluation cost grew without bound with label count | Inputs capped |

The retraction recheck, resumed-run cancellation and host and licence gates were read with no defect reproduced, which is not proof of soundness.
