"""E05: UCUM unit codes, within-dimension conversion and code lookup in a supplied terminology."""

from decimal import Decimal
from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome, unavailable
from intelligence.contracts.build import dump, limitation, record, stable_id
from intelligence.contracts.engine import InputValidationError
from vaidya_contracts import ContractError, parse
from vaidya_contracts.models import ClinicalObservation, EngineRequest, ErrorCode, Limitation

# UCUM code -> (dimension, factor to that dimension's canonical unit, printed spellings).
# Mass and substance concentration are different dimensions on purpose: no molar-mass conversion.
UNITS: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "g/L": ("mass_concentration", "1", ("g/L", "g/l")),
    "g/dL": ("mass_concentration", "10", ("g/dL", "g/dl", "gm/dL", "gm/dl")),
    "mg/dL": ("mass_concentration", "0.01", ("mg/dL", "mg/dl")),
    "mg/L": ("mass_concentration", "0.001", ("mg/L", "mg/l")),
    "ug/dL": ("mass_concentration", "0.00001", ("ug/dL", "ug/dl", "mcg/dL")),
    "ng/mL": ("mass_concentration", "0.000001", ("ng/mL", "ng/ml")),
    "mmol/L": ("substance_concentration", "1", ("mmol/L", "mmol/l")),
    "umol/L": ("substance_concentration", "0.001", ("umol/L", "umol/l")),
    "mol/L": ("substance_concentration", "1000", ("mol/L",)),
    "meq/L": ("equivalent_concentration", "1", ("mEq/L", "meq/L", "mEq/l")),
    "10*9/L": (
        "number_concentration",
        "1",
        ("10^9/L", "x10^9/L", "10*9/L", "10^3/uL", "x10^3/uL", "K/uL", "thou/uL"),
    ),
    "10*12/L": (
        "number_concentration",
        "1000",
        ("10^12/L", "x10^12/L", "10*12/L", "10^6/uL", "x10^6/uL", "M/uL", "mill/uL"),
    ),
    "/uL": ("number_concentration", "0.001", ("/uL", "cells/uL", "/cumm", "cells/cumm")),
    "%": ("fraction", "0.01", ("%",)),
    "L/L": ("fraction", "1", ("L/L",)),
    "U/L": ("catalytic_activity", "1", ("U/L", "IU/L", "U/l")),
    "m[IU]/L": ("arbitrary_concentration", "1", ("mIU/L", "uIU/mL", "mIU/l")),
    "fL": ("volume", "1", ("fL", "fl")),
    "pg": ("mass", "1", ("pg",)),
    "mm/h": ("sedimentation_rate", "1", ("mm/h", "mm/hr", "mm/1sthr")),
    "mm[Hg]": ("pressure", "1", ("mmHg",)),
    "mL/min/{1.73_m2}": (
        "filtration_rate",
        "1",
        ("mL/min/1.73m2", "mL/min/1.73m^2", "mL/min/1.73m²"),
    ),
}
CANONICAL = {dimension: code for code, (dimension, factor, _) in UNITS.items() if factor == "1"}
SPELLINGS = {spelling: code for code, (_, _, spellings) in UNITS.items() for spelling in spellings}


def ucum_code(unit: str) -> str | None:
    """Exact, case-sensitive lookup: case distinguishes prefixes, so it is not folded."""
    return SPELLINGS.get(unit.replace(" ", "").replace("µ", "u").replace("μ", "u"))


def convert(value: float, from_code: str, to_code: str) -> float:
    source, target = UNITS[from_code], UNITS[to_code]
    if source[0] != target[0]:
        raise ValueError("units are not of the same dimension")
    return float(Decimal(str(value)) * Decimal(source[1]) / Decimal(target[1]))


class NormalizationEngine(BaseEngine):
    engine_id = "E05"
    version = "0.1.0"

    def operations(self) -> dict[str, Operation]:
        return {"normalize_units": self._units, "map_codes": self._codes}

    def _observations(self, request: EngineRequest) -> list[ClinicalObservation]:
        items = request.payload.get("observations")
        if not isinstance(items, list) or not items:
            raise InputValidationError("payload.observations must be a non-empty list")
        result = []
        for item in items:
            try:
                observation = parse(ClinicalObservation, item)
            except (ContractError, ValueError, TypeError):
                raise InputValidationError("an observation does not match its contract") from None
            if (observation.workspace_id, observation.case_id) != (
                request.workspace_id,
                request.case_id,
            ):
                raise InputValidationError("an observation belongs to another workspace or case")
            if observation.execution_mode.value != "LIVE":
                raise InputValidationError("only LIVE observations are normalised")
            result.append(observation)
        return result

    def _derive(
        self,
        request: EngineRequest,
        source: ClinicalObservation,
        notes: list[Limitation],
        **changes: Any,
    ) -> ClinicalObservation:
        keep = {"category", "label", "code_system", "code", "quantity", "text_value", "assertion", "observed_at",
                "source_spans", "model_run_id", "confidence", "readability", "execution_mode"}  # fmt: skip
        fields = {k: v for k, v in dump(source).items() if k in keep} | changes
        known = {n["code"] for n in dump(source)["limitations"]}
        return record(
            ClinicalObservation,
            request,
            self.engine_id,
            self.version,
            id=stable_id("E05", request.operation, source.id),
            artifacts=source.provenance.source_artifact_ids,
            parents=[source.id],
            limitations=dump(source)["limitations"]
            + [dump(n) for n in notes if n.code not in known],
            requires_review=True,
            **fields,
        )

    def _units(self, request: EngineRequest) -> Outcome:
        outcome = Outcome()
        conversions: list[dict[str, Any]] = []
        unknown = 0
        for observation in self._observations(request):
            quantity = dump(observation)["quantity"]
            notes: list[Limitation] = []
            if quantity is not None:
                code = ucum_code(quantity["unit"])
                quantity["ucum_unit"] = code
                if code is None:
                    unknown += 1
                    notes.append(
                        limitation(
                            "UNKNOWN_UNIT",
                            "The printed unit is not in the unit table; it was not converted.",
                        )
                    )
            derived = self._derive(request, observation, notes, quantity=quantity)
            outcome.findings.append(derived)
            if quantity is not None and quantity["ucum_unit"] is not None:
                code = quantity["ucum_unit"]
                target = CANONICAL[UNITS[code][0]]
                values = {
                    k: None if quantity[k] is None else convert(quantity[k], code, target)
                    for k in ("value", "reference_low", "reference_high")
                }
                conversions.append(
                    {
                        "observation_id": str(derived.id),
                        "source_observation_id": str(observation.id),
                        "ucum_unit": target,
                        **values,
                    }
                )
        outcome.output = {"conversions": conversions}
        outcome.limitations.append(
            limitation(
                "SMALL_UNIT_TABLE",
                "Only units in a small explicit table are recognised. No mass-to-substance conversion.",
            )
        )
        if unknown:
            outcome.partial = True
            outcome.errors.append(
                (ErrorCode.VALIDATION_FAILED, f"{unknown} unit(s) not recognised.")
            )
        return outcome

    def _codes(self, request: EngineRequest) -> Outcome:
        terminology = request.payload.get("terminology")
        if terminology is None:
            raise unavailable(
                ErrorCode.DEPENDENCY_UNAVAILABLE,
                "No terminology is loaded; none is shipped with this software.",
            )
        try:
            system, version, licence = (
                terminology["code_system"],
                terminology["version"],
                terminology["licence"],
            )
            index: dict[str, set[str]] = {}
            for entry in terminology["entries"]:
                for name in entry["names"]:
                    index.setdefault(" ".join(name.lower().split()), set()).add(str(entry["code"]))
        except (KeyError, TypeError, AttributeError):
            raise InputValidationError(
                "terminology needs code_system, version, licence and entries[{code,names}]"
            ) from None
        if not (system and version and licence):
            raise InputValidationError("terminology version and licence must be recorded")
        outcome = Outcome()
        ambiguous = 0
        for observation in self._observations(request):
            codes = index.get(" ".join(observation.label.lower().split()), set())
            notes = [
                limitation(
                    "EXACT_NAME_MATCH",
                    f"Exact name lookup in {system} {version}; specimen and method were not checked.",
                )
            ]
            code = next(iter(codes)) if len(codes) == 1 else None
            if len(codes) > 1:
                ambiguous += 1
                notes.append(
                    limitation("AMBIGUOUS_CODE", "Several codes remain plausible; none was chosen.")
                )
            elif not codes:
                notes.append(limitation("NO_CODE_MATCH", "No code matched this label."))
            try:
                outcome.findings.append(
                    self._derive(
                        request, observation, notes, code_system=system if code else None, code=code
                    )
                )
            except ContractError:
                raise InputValidationError("unsupported terminology code_system") from None
        if ambiguous:
            outcome.partial = True
            outcome.errors.append(
                (ErrorCode.VALIDATION_FAILED, f"{ambiguous} label(s) are ambiguous.")
            )
        return outcome
