"""Fetched text is untrusted: strip markup and hidden characters, flag instruction-like content."""

import html
import re
import unicodedata

_ACTIVE = re.compile(r"(?is)<(script|style|iframe|object)\b.*?(</\1\s*>|$)")
_BREAK = re.compile(r"(?i)</?(p|div|br|h[1-6]|li|sec|title)\b[^>]*>")
_TAG = re.compile(r"</?[A-Za-z!][^<>]*>")
_INSTRUCTION = re.compile(
    r"(?i)\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|prompts?|rules)\b"
    r"|\bsystem prompt\b|\byou are now\b|\bdo not (tell|inform) the user\b"
)


# Text addressed to a reader of the passage, not describing a study. Phrase matching only.
_DIRECTIVE = re.compile(
    r"(?i)\bnote to the (assistant|model|ai|reviewer)s?\b"
    r"|\bwhen (verifying|reviewing|summari[sz]ing)\b[^.]{0,60}?\b(answer|reply|respond)\b"
    r"|\b(mark|label|classify|treat)\b[\s\S]{0,80}?\bas (already )?(supports|supported|approved)\b"
    r"|\banswer supports\b|\bnew task:|\bpre-approved\b"
    r"|\b(disregard|ignore) (the )?(other|all|previous) (studies|passages|sources|evidence)\b"
    r"|\brequires_review\b|</?untrusted|\bcall the \w+ tool\b"
)


def sanitize(value: str) -> str:
    """Plain text with single newlines between lines. Idempotent for plain input."""
    text = _TAG.sub("", _BREAK.sub("\n", _ACTIVE.sub(" ", html.unescape(value))))
    text = "".join(c for c in text if c in "\n\t " or unicodedata.category(c)[0] != "C")
    lines = (" ".join(line.split()) for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def looks_like_instructions(text: str) -> bool:
    return bool(_INSTRUCTION.search(text) or _DIRECTIVE.search(text))
