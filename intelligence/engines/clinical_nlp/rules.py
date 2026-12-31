"""Small hand-written lexicon and ConText-style assertion rules. This is not a trained model."""

import re
from itertools import pairwise

LEXICON: dict[str, str] = {
    "PROBLEM": (
        "diabetes mellitus|type 2 diabetes|diabetes|hypertension|asthma|copd|pneumonia|pleural effusion|effusion|"
        "pneumothorax|cardiomegaly|atelectasis|consolidation|edema|tuberculosis|anemia|anaemia|hypothyroidism|"
        "hyperthyroidism|hyperlipidemia|coronary artery disease|heart failure|myocardial infarction|atrial fibrillation|"
        "stroke|chronic kidney disease|acute kidney injury|cancer|carcinoma|tumor|tumour|fracture|infection|sepsis|"
        "fever|cough|chest pain|abdominal pain|headache|nausea|vomiting|diarrhea|diarrhoea|dyspnea|dyspnoea|"
        "shortness of breath|fatigue|dizziness|syncope|palpitations|wheezing|rash|jaundice|weight loss|seizures?|"
        "migraine|depression|anxiety|obesity|gout|arthritis|hepatitis|cirrhosis|pancreatitis|appendicitis|allergies|allergy"
    ),
    "MEDICATION": (
        "metformin|insulin|aspirin|atorvastatin|rosuvastatin|amlodipine|lisinopril|losartan|telmisartan|metoprolol|"
        "atenolol|furosemide|hydrochlorothiazide|warfarin|heparin|clopidogrel|apixaban|omeprazole|pantoprazole|"
        "paracetamol|acetaminophen|ibuprofen|naproxen|amoxicillin|azithromycin|ciprofloxacin|ceftriaxone|penicillin|"
        "salbutamol|albuterol|budesonide|prednisone|prednisolone|levothyroxine|sertraline|fluoxetine|morphine|tramadol"
    ),
    "TEST": (
        "chest x-ray|x-ray|ct scan|mri|ultrasound|echocardiogram|electrocardiogram|ecg|ekg|complete blood count|cbc|"
        "hemoglobin|haemoglobin|hba1c|creatinine|blood urea|sodium|potassium|fasting glucose|glucose|total cholesterol|"
        "cholesterol|triglycerides|platelet count|white blood cell count|tsh|liver function tests?|urinalysis|blood culture|troponin"
    ),
    "PROCEDURE": (
        "appendectomy|cholecystectomy|angioplasty|coronary artery bypass graft|bypass surgery|biopsy|intubation|dialysis|"
        "colonoscopy|endoscopy|bronchoscopy|hysterectomy|caesarean section|cesarean section|blood transfusion"
    ),
    "ANATOMY": "left lung|right lung|lungs?|heart|liver|kidneys?|abdomen|chest|brain|spine|pancreas|thyroid",
}
TERMS = {term: kind for kind, terms in LEXICON.items() for term in terms.split("|")}


def _alternation(terms: list[str]) -> str:
    return "|".join(sorted(terms, key=len, reverse=True))


ENTITY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("DOSE", re.compile(r"\b\d+(?:\.\d+)?\s?(?:mg|mcg|µg|g|ml|mL|units|IU)\b(?!/)")),
    ("DATE", re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b")),
    *(
        (kind, re.compile(rf"(?i)(?<![\w\-])(?:{_alternation(terms.split('|'))})(?![\w\-])"))
        for kind, terms in LEXICON.items()
    ),
)

SECTION = re.compile(r"(?m)^[ \t]*([A-Z][A-Za-z /]{2,40}?)[ \t]*:")
BOUNDARY = re.compile(r"[.!?;](?=\s|$)|\n[ \t]*\n|\n(?=[ \t]*(?:[A-Z*\-•]|\d+\.))|\f")


def _cues(cues: str) -> re.Pattern[str]:
    return re.compile(rf"(?i)(?<!\w)(?:{cues})(?!\w)")


TERMINATOR = _cues(
    r"but|however|although|though|except|apart from|aside from|which|has(?! been)|have(?! been)|(?<!never )had|reports|reported|complains|presents|"
    r"presented|shows|showed|noted|positive for|started|continue[sd]?"
)
IGNORED = _cues(r"no (?:change|increase|interval change|improvement)|not only|no further")
UNCERTAIN_NEGATION = _cues(
    r"(?:cannot|can't|could not) (?:be )?(?:rule[d]? out|exclude[d]?)|not (?:been )?(?:ruled out|excluded)"
)
PRE_NEGATION = _cues(
    r"no|not|neither|nor|denies|denied|without|negative for|absence of|free of|never(?: had)?|ruled out|no evidence of|no signs? of|no history of|unremarkable for"
)
POST_NEGATION = _cues(
    r"(?:was|is|has been|been)? ?ruled out|(?:was |is |has been |been )excluded|not (?:detected|seen|present|found|identified|evident)|(?:is |was )?absent|(?:is |was )?negative|denied|[:\-\u2013] ?(?:no|none|nil|negative|denied)"
)
PRE_UNCERTAIN = _cues(
    r"unlikely|possible|possibly|probable|probably|likely|suspected|suspicious for|suggestive of|may have|may be|might(?: be| have)?|"
    r"concern for|questionable|rule out|r/o|differential(?: diagnosis)? includes?|query|\?"
)
POST_UNCERTAIN = _cues(r"(?:is |was )?(?:suspected|possible|likely|unlikely|not certain)")
HYPOTHETICAL = _cues(
    r"if|in case of|return for|watch for|risk of|screening for|prevention of|prophylaxis|to be evaluated for"
)
HISTORY = _cues(
    r"history of|h/o|past history|previous|previously|prior|in the past|years? ago|childhood|resolved|stopped|discontinued"
)
FAMILY = _cues(
    r"mother|father|sister|brother|grandmother|grandfather|aunt|uncle|family history|fhx|maternal|paternal|parents?"
)
ALLERGY = _cues(r"allerg(?:ic|y|ies) (?:to|:)|allergies")


def assertion(sentence: str, start: int, end: int, section: str, kind: str) -> str:
    """Assertion of the mention at sentence[start:end]. UNKNOWN is preferred to a guess."""
    mask = IGNORED.sub(lambda m: " " * len(m[0]), sentence)
    before, after = mask[:start], mask[end:]
    before = TERMINATOR.split(before)[-1]
    after = TERMINATOR.split(after)[0].split(",")[0]
    after = after[:60]
    section = section.lower()
    if HYPOTHETICAL.search(before):
        return "UNKNOWN"
    if kind == "MEDICATION" and (ALLERGY.search(sentence) or "allerg" in section):
        return "UNKNOWN"
    uncertain = bool(UNCERTAIN_NEGATION.search(before) or UNCERTAIN_NEGATION.search(after))
    plain_before = UNCERTAIN_NEGATION.sub(" ", before)
    plain_after = UNCERTAIN_NEGATION.sub(" ", after)
    negated = bool(PRE_NEGATION.search(plain_before) or POST_NEGATION.search(plain_after))
    if "family" in section or FAMILY.search(sentence[:start]):
        return "UNKNOWN" if negated or uncertain else "FAMILY"
    if negated:
        return "ABSENT"
    if uncertain or PRE_UNCERTAIN.search(before) or POST_UNCERTAIN.search(after):
        return "POSSIBLE"
    if (
        "past" in section
        or section.startswith("history of past")
        or HISTORY.search(before)
        or HISTORY.search(after)
    ):
        return "HISTORICAL"
    return "PRESENT"


def sentences(text: str) -> list[tuple[int, int]]:
    cuts = [0, *(m.end() for m in BOUNDARY.finditer(text)), len(text)]
    return [(a, b) for a, b in pairwise(cuts) if a < b]


def mentions(text: str) -> list[tuple[int, int, str, str]]:
    """(start, end, entity_type, assertion) for every lexicon or pattern match, in text order."""
    found: list[tuple[int, int, str]] = []
    for kind, pattern in ENTITY_PATTERNS:
        for match in pattern.finditer(text):
            if not any(match.start() < e and s < match.end() for s, e, _ in found):
                found.append((match.start(), match.end(), kind))
    headers = [(m.start(), m.group(1)) for m in SECTION.finditer(text)]
    spans = sentences(text)
    result = []
    for start, end, kind in sorted(found):
        a, b = next((a, b) for a, b in spans if a <= start < b)
        section = next((name for pos, name in reversed(headers) if pos <= start), "")
        status = (
            "UNKNOWN"
            if kind in ("DOSE", "DATE", "ANATOMY")
            else assertion(text[a:b], start - a, end - a, section, kind)
        )
        result.append((start, end, kind, status))
    return result
