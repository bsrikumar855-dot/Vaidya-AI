# Dataset Registry

**No dataset has been downloaded or approved.** A dataset may be used only when its row is `APPROVED`. The machine-readable manifest goes in `datasets/manifests/`; data files are never committed.

## Approval checklist

Source and version; licence text read and linked; permitted uses (research, commercial, redistribution, sending to external providers); de-identification statement; access conditions; checksum; known label problems; overlap with model training data; named approver.

## Candidates

Terms below must be read at the source before approval; nothing here is a statement of what they permit.

| Id | Dataset | Intended use | Access | Status |
| --- | --- | --- | --- | --- |
| DS-01 | Project-made synthetic laboratory reports and notes | E01–E05, contract and safety tests | To be generated in-house | PLANNED |
| DS-02 | Project-made claim set with human labels | E19, FR-0601–0603 | To be created | PLANNED |
| DS-03 | Project-made retrieval questions | E07–E10 | To be created | PLANNED |
| DS-04 | NIH ChestX-ray14 | E06 internal testing | Public; terms pending verification | PENDING |
| DS-05 | CheXpert | E06 external testing | Registration and agreement; pending | PENDING |
| DS-06 | MIMIC-CXR | E06 external testing | Credentialed access; pending | PENDING |
| DS-07 | SciFact | E19 baseline | Public; terms pending verification | PENDING |
| DS-08 | BioASQ | E07, E09 baseline | Registration; pending | PENDING |
| DS-09 | n2c2 clinical NLP sets | E04 | Data use agreement; pending | PENDING |

Credentialed datasets must not be sent to external LLM providers unless the agreement expressly allows it, and must not be reachable from CI.

Chest X-ray models are often trained on DS-04 to DS-06. Check the manifest's training data before treating any of them as held out.
