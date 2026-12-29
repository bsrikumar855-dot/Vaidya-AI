# Clinical NLP and Normalization

Design for E04 and E05 (FR-0403, FR-0404). Status: NOT_STARTED.

## E04: entities and context

Entity types and assertions are those in `ClinicalEntity`. Context is as important as the entity:

| Text | Entity | Assertion |
| --- | --- | --- |
| "No evidence of pneumonia" | pneumonia | `ABSENT` |
| "Possible effusion" | effusion | `POSSIBLE` |
| "History of asthma" | asthma | `HISTORICAL` |
| "Mother had diabetes" | diabetes | `FAMILY` |
| "Pneumonia cannot be excluded" | pneumonia | `POSSIBLE` |

Approach: medspaCy rules (sections, ConText) as an inspectable baseline, compared with a biomedical transformer on the same evaluation set. The transformer is adopted only if it is measurably better. Rules and models both record their version in `provenance`.

An entity without a source span is not emitted. LLM extraction, if tried, must return spans that match the text exactly; others are dropped.

## E05: codes and units

1. Map analyte names to LOINC using name, specimen, property, method and unit together. One clear match sets the code; several leave `code: null` with the candidates noted as a limitation.
2. Map units to UCUM. Keep the printed unit in `unit`.
3. Convert only within one dimension. Mass to substance concentration needs an analyte-specific factor from a reviewed table.
4. Never change the original value; the conversion is a derived result with provenance.
5. Reference ranges come from the report. No general range is filled in.

## Licensing

| Resource | Constraint | Decision |
| --- | --- | --- |
| medspaCy 1.3.1 | MIT code. No Python 3.11 wheel listed for the current PyPI release, so its native dependency may need compiling | Test installation first |
| spaCy and scispaCy models | Licence differs per model and training corpus | Manifest per model |
| scispaCy UMLS linker | UMLS Metathesaurus needs an individual UMLS licence and has source-specific limits | Not used by default |
| SNOMED CT | Needs a member-country or affiliate licence | Code system stays in the contract; no content shipped |
| LOINC | Free with notice; some answer lists have third-party terms | Operator downloads; table never committed |
| UCUM | BSD-like terms with notice (secondary source) | Confirm, then pin a release |
| ICD-10 variants, RxNorm | Differ by country and source | Pending |

Details: [sources.yaml](../../knowledge/source-registry/sources.yaml).

## Evaluation

Entity F1 per type, assertion accuracy with separate reporting for `ABSENT` (a missed negation reverses the meaning), LOINC top-1 accuracy and abstention rate, unit mapping accuracy, and conversion tests against known values.
