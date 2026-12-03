"""Stable task fingerprints for provider prompts with request-local values."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

_VARIABLE = re.compile(
    r"(?P<uuid>\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b)"
    r"|(?P<email>\b[\w.+%-]+@[\w.-]+\.[a-z]{2,}\b)"
    r"|(?P<date>\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4})"
    r"(?:[T ]\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?\b)"
    r"|(?P<identifier>\d{6,})",
    re.IGNORECASE,
)
_REQUEST_ID = re.compile(
    r"(?i)(\b(?:user|customer|account|request|session|ticket|order)[ _-](?:id|number)"
    r"\s*(?:[=:#]\s*)?)(?=[\w-]*\d)[\w-]+"
)
_NAMED_DATE = re.compile(
    r"(?i)\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b"
)
_NAME = re.compile(
    r"(?im)(\b(?:user|customer|account holder|requester)[ \t]+name[ \t]*[:=][ \t]*)"
    r"[^\n;,.!?]+"
)


def _mask(text: str) -> str:
    text = _NAME.sub(r"\g<1><name>", text)
    text = _NAMED_DATE.sub("<date>", text)
    text = _REQUEST_ID.sub(r"\g<1><identifier>", text)
    return _VARIABLE.sub(lambda match: f"<{match.lastgroup}>", text)


def prompt_text(value: Any) -> tuple[str, ...]:
    """Extract prompt text, discarding provider transport and cache metadata."""
    if isinstance(value, str):
        return (value,)
    if isinstance(value, list):
        return tuple(text for part in value for text in prompt_text(part))
    if isinstance(value, dict) and value.get("type") in ("text", "input_text"):
        return prompt_text(value.get("text", value.get("content")))
    return ()


def fingerprint(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:24]


def template(prompt: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(_mask(part) for part in prompt)
