"""E20: confidence stays null unless a method produced it. No calibration map exists yet.

"calibrate" is deliberately not offered: there is no fitted calibration to apply.
"""

import re

from intelligence.contracts.base import BaseEngine, Operation, Outcome
from intelligence.contracts.build import dump, limitation
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.safety.inputs import many, one
from vaidya_contracts.models import ClinicalObservation, EngineRequest, Limitation

# Sources the uncertainty design never accepts as a confidence value.
_FORBIDDEN = re.compile(r"self|llm|language model|verbal|ocr|retriev|rerank|agreement", re.I)


class UncertaintyEngine(BaseEngine):
    engine_id = "E20"

    def operations(self) -> dict[str, Operation]:
        return {"assess": self.assess}

    def assess(self, request: EngineRequest) -> Outcome:
        observations = many(request, "observations", ClinicalObservation)
        findings = []
        codes: dict[str, str] = {}
        for observation in observations:
            if observation.execution_mode.value != "LIVE":
                raise InputValidationError("only LIVE observations can be assessed")
            confidence = observation.confidence
            added: dict[str, str] = {}
            if confidence is not None and (
                confidence.calibrated or _FORBIDDEN.search(confidence.method)
            ):
                # No calibration map is registered, so a "calibrated" claim cannot be checked.
                confidence = None
                added["CONFIDENCE_REMOVED"] = "A confidence without accepted evidence was removed."
            added["UNCALIBRATED"] = "No calibration exists for this value."
            if observation.readability.value != "READABLE":
                added["INPUT_UNREADABLE"] = "Part of the input could not be read reliably."
            if observation.observed_at is None:
                added["MISSING_DATE"] = "The observation has no date."
            codes |= added
            have = {x.code for x in observation.limitations}
            data = dump(observation) | {
                "confidence": dump(confidence) if confidence else None,
                "limitations": [dump(x) for x in observation.limitations]
                + [dump(limitation(c, m)) for c, m in added.items() if c not in have],
            }
            findings.append(one(request, ClinicalObservation, data))
        limitations: list[Limitation] = [limitation(c, m) for c, m in codes.items()]
        return Outcome(findings=findings, limitations=limitations)
