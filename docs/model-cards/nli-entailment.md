# Entailment model

Status: no model selected, `UNAVAILABLE`. Used by E18 and E19 for FR-0602, FR-0603 and FR-1002.

The task is to decide whether a passage supports, contradicts or is neutral to one atomic claim. Options are a local NLI model or a configured LLM that differs from the generator.

**Selection benchmark:** labelled claim and passage pairs. The primary metric is the false-support rate, because a wrong `SUPPORTED` is the most harmful error. Include numeric thresholds, negation, wrong population and unrelated evidence.

**Meaning of the result:** `SUPPORTED` says that the cited passages support the claim. It does not say that the claim is true or applies to a person.
