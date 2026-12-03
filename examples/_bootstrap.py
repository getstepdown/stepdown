"""Shared offline fixtures for examples using the installed Stepdown core."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stepdown as sd  # noqa: E402 -- source-checkout examples

__all__ = ["sd", "pairs", "fake_teacher"]


def pairs(count=1800):
    return [
        (f"{label} ticket reference {i}", label)
        for label in ("refund", "shipping", "bug")
        for i in range(count // 3)
    ]


def fake_teacher(text):
    return next(
        (label for label in ("refund", "shipping", "bug") if label in text.lower()),
        "other",
    )
