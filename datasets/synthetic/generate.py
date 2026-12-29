"""Deterministic synthetic clinical documents with ground truth (TEST-001).

    python datasets/synthetic/generate.py OUT_DIR [--seed 20260101] [--count 5]

Everything is invented. Outputs are not committed; the seed reproduces them.
"""

import argparse
import hashlib
import io
import json
import random
from pathlib import Path
from typing import Any

GENERATOR_VERSION = "1.0.0"
DEFAULT_SEED = 20260101
BANNER = "SYNTHETIC — NOT A PATIENT RECORD"

# label, unit, reference low, reference high, decimals
ANALYTES = (
    ("Hemoglobin", "g/dL", 12.0, 16.0, 1),
    ("WBC Count", "10^3/uL", 4.0, 11.0, 1),
    ("Platelet Count", "10^3/uL", 150, 450, 0),
    ("MCV", "fL", 80.0, 100.0, 1),
    ("Fasting Glucose", "mg/dL", 70, 100, 0),
    ("HbA1c", "%", 4.0, 5.6, 1),
    ("Serum Creatinine", "mg/dL", 0.6, 1.3, 2),
    ("Sodium", "mmol/L", 135, 145, 0),
    ("Potassium", "mmol/L", 3.5, 5.1, 1),
    ("ALT (SGPT)", "U/L", 7, 56, 0),
    ("TSH", "mIU/L", 0.4, 4.0, 2),
    ("Vitamin B12", "ng/mL", 0.2, 0.9, 2),
)
FIRST = ("Zorvan", "Quilla", "Brimwen", "Tavik", "Ophira", "Kestrel")
LAST = ("Testerly", "Mockford", "Samplewala", "Fictara", "Placeholm", "Dummett")

# (sentence, [(mention, assertion)]). Some phrasings are deliberately not anticipated by any rule.
SENTENCES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("No evidence of pneumonia.", (("pneumonia", "ABSENT"),)),
    ("Patient denies chest pain.", (("chest pain", "ABSENT"),)),
    (
        "No fever, cough or wheezing.",
        (("fever", "ABSENT"), ("cough", "ABSENT"), ("wheezing", "ABSENT")),
    ),
    ("Pneumothorax was ruled out.", (("Pneumothorax", "ABSENT"),)),
    ("Blood culture negative for infection.", (("infection", "ABSENT"),)),
    ("Lungs clear without consolidation.", (("consolidation", "ABSENT"),)),
    ("Pleural effusion is not present.", (("Pleural effusion", "ABSENT"),)),
    ("Appendicitis has been excluded.", (("Appendicitis", "ABSENT"),)),
    ("Examination unremarkable for jaundice.", (("jaundice", "ABSENT"),)),
    ("No nausea but reports headache.", (("nausea", "ABSENT"), ("headache", "PRESENT"))),
    ("Reports fatigue and dizziness.", (("fatigue", "PRESENT"), ("dizziness", "PRESENT"))),
    ("Known hypertension on amlodipine.", (("hypertension", "PRESENT"), ("amlodipine", "PRESENT"))),
    ("Currently taking metformin 500 mg twice daily.", (("metformin", "PRESENT"),)),
    ("Possible pleural effusion on the right.", (("pleural effusion", "POSSIBLE"),)),
    ("Tuberculosis cannot be excluded.", (("Tuberculosis", "POSSIBLE"),)),
    ("Findings suspicious for carcinoma.", (("carcinoma", "POSSIBLE"),)),
    ("History of asthma in childhood.", (("asthma", "HISTORICAL"),)),
    ("Previous appendectomy.", (("appendectomy", "HISTORICAL"),)),
    ("Mother had diabetes.", (("diabetes", "FAMILY"),)),
    ("Family history of stroke.", (("stroke", "FAMILY"),)),
)


def _identity(rng: random.Random) -> list[tuple[str, str, str]]:
    """(type, cue line, identifier text)."""
    name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    mrn = f"SYN-{rng.randrange(100000, 999999)}"
    dob = f"{rng.randrange(1940, 2000)}-{rng.randrange(1, 13):02d}-{rng.randrange(1, 29):02d}"
    phone = f"555-{rng.randrange(100, 999)}-{rng.randrange(1000, 9999)}"
    email = f"{name.split()[0].lower()}.{rng.randrange(10, 99)}@example.invalid"
    return [
        ("NAME", f"Patient Name: {name}", name),
        ("MRN", f"MRN: {mrn}", mrn),
        ("DATE_OF_BIRTH", f"DOB: {dob}", dob),
        ("PHONE", f"Phone: {phone}", phone),
        ("EMAIL", f"Email: {email}", email),
    ]


def _labs(rng: random.Random) -> list[dict[str, Any]]:
    rows = []
    for label, unit, low, high, places in rng.sample(ANALYTES, 8):
        value = round(rng.uniform(low * 0.7, high * 1.3), places)
        rows.append(
            {
                "label": label,
                "value": value,
                "value_text": f"{value:.{places}f}",
                "unit": unit,
                "low": low,
                "high": high,
            }
        )
    return rows


def _lab_pdf(identity: list[tuple[str, str, str]], labs: list[dict[str, Any]], date: str) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas

    buffer = io.BytesIO()
    pdf = Canvas(buffer, pagesize=A4, invariant=1)
    y = 800
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, y, BANNER)
    pdf.setFont("Helvetica", 11)
    for _, line, _ in identity:
        y -= 18
        pdf.drawString(50, y, line)
    y -= 18
    pdf.drawString(50, y, f"Collected: {date}")
    y -= 36
    for column, heading in zip(
        (50, 250, 340, 440), ("Test", "Result", "Unit", "Reference Range"), strict=True
    ):
        pdf.drawString(column, y, heading)
    for row in labs:
        y -= 22
        pdf.drawString(50, y, row["label"])
        pdf.drawString(250, y, row["value_text"])
        pdf.drawString(340, y, row["unit"])
        pdf.drawString(440, y, f"{row['low']} - {row['high']}")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _scan(digital: bytes, rng: random.Random, *, degraded: bool) -> bytes:
    """Rasterise into an image-only PDF; optionally low resolution, blurred and noisy."""
    import numpy
    import pypdfium2 as pdfium
    from PIL import Image, ImageFilter
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas

    source = pdfium.PdfDocument(digital)
    image = source[0].render(scale=(80 if degraded else 200) / 72).to_pil().convert("L")
    source.close()
    if degraded:
        image = image.filter(ImageFilter.GaussianBlur(0.7))
        noise = numpy.random.default_rng(rng.randrange(2**32)).normal(
            0, 22, (image.height, image.width)
        )
        image = Image.fromarray(numpy.clip(numpy.asarray(image) + noise, 0, 255).astype("uint8"))
    buffer = io.BytesIO()
    pdf = Canvas(buffer, pagesize=A4, invariant=1)
    pdf.drawImage(ImageReader(image), 0, 0, width=A4[0], height=A4[1])
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _note(
    rng: random.Random, identity: list[tuple[str, str, str]]
) -> tuple[str, list[dict[str, str]], list[dict[str, str]]]:
    chosen = rng.sample(SENTENCES, 9)
    # A second, uncued mention of another invented person: a hard case for cue-based detection.
    relative = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    lines = [BANNER, *(line for _, line, _ in identity), "Assessment:"]
    lines += [sentence for sentence, _ in chosen]
    lines.append(f"Discussed the plan with {relative} by telephone.")
    identifiers = [{"type": kind, "text": text} for kind, _, text in identity]
    identifiers.append({"type": "NAME", "text": relative})
    entities = [
        {"text": m, "assertion": a, "sentence": s} for s, expected in chosen for m, a in expected
    ]
    return "\n".join(lines) + "\n", identifiers, entities


def generate(out_dir: Path, seed: int = DEFAULT_SEED, count: int = 5) -> dict[str, Any]:
    """Write the dataset and return the ground truth (also written to ground_truth.json)."""
    rng = random.Random(seed)  # noqa: S311 - reproducibility, not security
    out_dir.mkdir(parents=True, exist_ok=True)
    documents: list[dict[str, Any]] = []

    def save(name: str, data: bytes, **truth: Any) -> None:
        (out_dir / name).write_bytes(data)
        documents.append({"file": name, "sha256": hashlib.sha256(data).hexdigest(), **truth})

    for i in range(count):
        identity, labs = _identity(rng), _labs(rng)
        date = f"2025-{rng.randrange(1, 13):02d}-{rng.randrange(1, 29):02d}"
        digital = _lab_pdf(identity, labs, date)
        truth = {
            "kind": "lab",
            "labs": labs,
            "identifiers": [{"type": k, "text": t} for k, _, t in identity],
        }
        save(f"lab_{i}_digital.pdf", digital, variant="digital", **truth)
        save(
            f"lab_{i}_scanned.pdf", _scan(digital, rng, degraded=False), variant="scanned", **truth
        )
        save(
            f"lab_{i}_degraded.pdf", _scan(digital, rng, degraded=True), variant="degraded", **truth
        )
        note, identifiers, entities = _note(rng, _identity(rng))
        save(
            f"note_{i}.txt",
            note.encode("utf-8"),
            kind="note",
            variant="text",
            identifiers=identifiers,
            entities=entities,
        )

    truth_set = {
        "dataset_id": "vaidya-synthetic-clinical",
        "version": GENERATOR_VERSION,
        "kind": "SYNTHETIC",
        "seed": seed,
        "count": count,
        "documents": documents,
    }
    (out_dir / "ground_truth.json").write_text(
        json.dumps(truth_set, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return truth_set


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    result = generate(args.out_dir, args.seed, args.count)
    print(f"wrote {len(result['documents'])} documents to {args.out_dir}")
