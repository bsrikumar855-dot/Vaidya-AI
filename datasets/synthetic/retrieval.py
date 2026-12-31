"""Deterministic synthetic retrieval benchmark: invented passages and judged queries.

    python datasets/synthetic/retrieval.py OUT.json [--seed 20260101]

Drugs and findings are invented. 27 drugs have 6 passages each. Each passage has one query that
it alone answers. 40 further queries cannot be answered by the corpus. Some query phrasings share
few words with their passage on purpose, so exact-word search alone cannot solve the set.
"""

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any

GENERATOR_VERSION = "1.0.0"
DEFAULT_SEED = 20260101

STEMS = ("Zor", "Quel", "Brim", "Tav", "Lum", "Vex", "Nor", "Dal", "Fen")
ENDS = ("vane", "lidine", "asol", "etin", "oprane", "imab")
ABSENT_STEMS = ("Hask", "Pru", "Mib")

# aspect -> (slot values, passage phrasings, query phrasings). {d} drug, {x} slot value.
ASPECTS: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    "efficacy": (
        ("high blood pressure", "raised blood sugar", "poor sleep", "joint pain", "low mood",
         "acid reflux", "seasonal wheeze", "recurrent headache", "thin bones"),
        (
            "In the fictional trial, {d} reduced {x} over twelve weeks compared with placebo.",
            "Adults given {d} in an invented study showed a clear improvement in {x}.",
            "The mock registry reports that {d} is used to treat {x} in adults.",
        ),
        ("Does {d} help with {x}?", "{d} benefit for {x}", "what condition is {d} prescribed for"),
    ),
    "adverse": (
        ("a dry cough", "swollen ankles", "a metallic taste", "daytime sleepiness", "loose stools",
         "a skin rash", "muscle cramps", "ringing in the ears", "hair thinning"),
        (
            "Participants taking {d} commonly developed {x} in the pretend safety cohort.",
            "The most frequent adverse event recorded with {d} was {x}.",
            "Several volunteers stopped {d} because of {x}.",
        ),
        ("{d} side effects", "what unwanted symptoms can {d} cause", "is {d} poorly tolerated"),
    ),
    "interaction": (
        ("grapefruit juice", "alcohol", "antacid tablets", "iron supplements", "St John's wort",
         "blood thinners", "water pills", "sleeping tablets", "seizure medicines"),
        (
            "{d} should not be combined with {x}, which raised its blood levels in the mock study.",
            "Concentrations of {d} changed markedly when it was taken together with {x}.",
            "The invented label warns against using {x} during treatment with {d}.",
        ),
        ("{d} interaction with {x}", "can I take {x} while on {d}", "what must be avoided with {d}"),
    ),
    "renal": (
        ("halved", "reduced by a quarter", "given every other day", "stopped entirely",
         "lowered to one weekly tablet"),
        (
            "When kidney filtration is severely reduced, the dose of {d} should be {x}.",
            "In patients with renal impairment the fictional protocol requires {d} to be {x}.",
            "Creatinine clearance below thirty: {d} is {x}.",
        ),
        ("{d} dose in kidney disease", "how to adjust {d} for poor renal function",
         "{d} when eGFR is low"),
    ),
    "administration": (
        ("with the evening meal", "on an empty stomach", "first thing in the morning",
         "just before bed", "with a full glass of water"),
        (
            "{d} tablets are to be swallowed {x}.",
            "Absorption of {d} was best when each dose was taken {x}.",
            "The invented leaflet advises taking {d} {x}.",
        ),
        ("when should {d} be taken", "{d} with or without food", "best time of day for {d}"),
    ),
    "monitoring": (
        ("liver enzymes", "serum potassium", "platelet counts", "thyroid function",
         "the heart tracing", "fasting lipids"),
        (
            "Clinicians following the mock protocol check {x} every three months during {d} therapy.",
            "Before starting {d}, a baseline measurement of {x} is required.",
            "Long-term {d} use calls for periodic review of {x}.",
        ),
        ("which blood tests are needed on {d}", "{d} monitoring requirements",
         "follow-up checks for people taking {d}"),
    ),
}  # fmt: skip
ABSENT_ASPECTS = (
    "is {d} safe in pregnancy", "price of {d} per month", "{d} use in newborn babies",
    "can {d} be crushed for a feeding tube", "{d} and driving a heavy vehicle",
)  # fmt: skip
OFF_TOPIC = (
    "orbital mechanics of comets", "sourdough hydration ratio", "how to prune apple trees",
    "rules of a chess castling move", "best tyre pressure for a touring bicycle",
    "history of the printing press", "tuning a violin by ear", "repotting a cactus",
    "how tides are predicted", "writing a haiku", "paint drying time on plaster",
    "knitting a sock heel", "migration routes of swallows", "sharpening a kitchen knife",
)  # fmt: skip


def generate(seed: int = DEFAULT_SEED) -> dict[str, Any]:
    """{"corpus": {id: text}, "queries": [{"text", "relevant": [id], "kind"}], ...}."""
    rng = random.Random(seed)  # noqa: S311 - reproducibility, not security
    drugs = rng.sample([s + e for s in STEMS for e in ENDS], 27)
    corpus: dict[str, str] = {}
    queries: list[dict[str, Any]] = []
    for i, drug in enumerate(drugs):
        for aspect, (slots, passages, asks) in ASPECTS.items():
            key = f"{aspect}-{i:02d}"
            value = rng.choice(slots)
            text = rng.choice(passages).format(d=drug, x=value)
            corpus[key] = text[0].upper() + text[1:]
            ask = rng.choice(asks).format(d=drug, x=value)
            queries.append({"text": ask, "relevant": [key], "kind": aspect})
    absent = [s + e for s in ABSENT_STEMS for e in ENDS]
    for drug in rng.sample(absent, 13):
        aspect = rng.choice(sorted(ASPECTS))
        slots, _, asks = ASPECTS[aspect]
        ask = rng.choice(asks).format(d=drug, x=rng.choice(slots))
        queries.append({"text": ask, "relevant": [], "kind": "unknown_drug"})
    for drug in rng.sample(drugs, 13):
        ask = rng.choice(ABSENT_ASPECTS).format(d=drug)
        queries.append({"text": ask, "relevant": [], "kind": "unknown_aspect"})
    queries += [{"text": t, "relevant": [], "kind": "off_topic"} for t in OFF_TOPIC]
    return {
        "dataset_id": "vaidya-synthetic-retrieval",
        "version": GENERATOR_VERSION,
        "kind": "SYNTHETIC",
        "seed": seed,
        "corpus": corpus,
        "queries": queries,
    }


def checksum(dataset: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(dataset, sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    data = generate(args.seed)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"{len(data['corpus'])} passages, {len(data['queries'])} queries, {checksum(data)}")
