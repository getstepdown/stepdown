#!/usr/bin/env python3
"""Fail on missing local result citations; this checks paths, not numerical truth."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    failures = []
    for doc in sorted((root / "docs").rglob("*.md")):
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text()):
            if "results/" in target and "://" not in target:
                if not (doc.parent / target).resolve().exists():
                    failures.append(f"{doc.relative_to(root)}: {target}")
    return failures


if __name__ == "__main__":
    missing = check()
    print(
        "\n".join(missing)
        if missing
        else "All local result citations exist (numbers still require review)."
    )
    raise SystemExit(bool(missing))
