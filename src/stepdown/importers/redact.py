"""Opt-in pattern redaction for common identifiers."""

import re
from collections.abc import Callable, Sequence

_PATTERNS = {
    "email": re.compile(r"(?i)\b[\w.+%-]+@[\w.-]+\.[a-z]{2,}\b"),
    "phone": re.compile(
        r"(?<![\w.+:\-])(?:"
        r"\+\d{1,3}[ -]?(?:\(\d{1,4}\)|\d{1,4})(?:[ -]?\d{2,5}){1,3}"
        r"|(?:1[ .-]?)?(?:\(\d{3}\)[ .-]?|\d{3}[ .-]?)\d{3}[ .-]?\d{4}"
        r")(?![\w.:]|[ -]\d)"
    ),
    "card": re.compile(r"(?<!\w)(?:\d[ -]?){12,18}\d(?!\w)"),
    "iban": re.compile(r"(?i)\b[a-z]{2}\d{2}(?: ?[a-z0-9]){11,30}\b"),
}
REDACTORS = tuple(_PATTERNS)

_CURRENCY = re.compile(r"(?i)^\s*(?:USD|EUR|GBP|CAD|AUD|JPY|CHF|\$|€|£|¥)(?!\w)")
_AMOUNT = re.compile(r"(?i)(?:\b(?:USD|EUR|GBP|CAD|AUD|JPY|CHF)|[\$€£¥])\s*$")


def _phone(match: re.Match[str]) -> str:
    value = match[0]
    if not 10 <= sum(char.isdecimal() for char in value) <= 15:
        return value
    if not value.startswith("+") and (
        _CURRENCY.match(match.string[match.end() : match.end() + 20])
        or _AMOUNT.search(match.string[max(0, match.start() - 20) : match.start()])
    ):
        return value
    return "[PHONE]"


def make_redactor(names: Sequence[str]) -> Callable[[str], str]:
    """Build a redactor, for example `make_redactor(["email", "card"])`."""
    if unknown := set(names) - _PATTERNS.keys():
        raise ValueError(f"Unknown redactors: {', '.join(sorted(unknown))}.")

    def redact(text: str) -> str:
        # Specific patterns first so phone detection cannot split a card number.
        for name in ("iban", "card", "email", "phone"):
            if name in names:
                if name == "phone":
                    text = _PATTERNS[name].sub(_phone, text)
                else:
                    text = _PATTERNS[name].sub(f"[{name.upper()}]", text)
        return text

    return redact
