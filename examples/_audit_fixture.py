"""Prepare synthetic exports with the public record/compile API."""

import json
import tempfile
from collections import Counter
from pathlib import Path

from _bootstrap import fake_teacher, sd
from fixtures.generate import records

LABELS = {"refund", "shipping", "bug"}


def extract(row, kind):
    if kind == "openai":
        messages = row["messages"]
        response = row["response"]["choices"][0]
        if response["message"].get("refusal") or response.get("finish_reason") != "stop":
            raise ValueError("refusal_or_incomplete")
        output = response["message"]["content"]
        system = messages[0]["content"]
    elif kind == "anthropic":
        if row["response"]["stop_reason"] != "end_turn":
            raise ValueError("refusal_or_incomplete")
        if any(b["type"] != "text" for b in row["response"]["content"]):
            raise ValueError("non_text_block")
        messages = row["request"]["messages"]
        output = "".join(b["text"] for b in row["response"]["content"])
        system = row["request"]["system"]
    else:
        messages = row["input"]
        output = row["output"]
        system = row["name"]
    if system != "ticket-v1":
        raise ValueError("different_step")
    text = next(m["content"] for m in reversed(messages) if m["role"] == "user")
    if not isinstance(text, str) or not isinstance(output, str):
        raise ValueError("missing_io")
    if output.strip().startswith("{"):
        output = json.loads(output)["label"]
    output = output.strip().casefold()
    if output not in LABELS:
        raise ValueError("non_enum_output")
    return text, output


def main(kind):
    dropped = Counter()
    pairs = []
    # Expand original templates in memory; the checked-in 13-row fixture is for review.
    for row in records(kind, 1800):
        try:
            pairs.append(extract(row, kind))
        except (KeyError, IndexError, StopIteration, TypeError):
            dropped["missing_io"] += 1
        except ValueError as e:
            dropped[str(e)] += 1
    with tempfile.TemporaryDirectory(prefix="stepdown-audit-fixture-") as scratch:
        step = sd.Step("synthetic-export", fake_teacher, store=Path(scratch) / "logs.jsonl")
        step.record(pairs)
        compiled = step.compile(target_error=0.02, confidence=0.95, shadow_rate=0, seed=0)
        assert compiled.route("refund ticket reference 99").tier != "fallback"
        print("Prepared synthetic rows:", len(pairs), "Dropped:", dict(dropped))
        print(compiled.report.to_markdown())
        print(
            "This demonstrates Step.record/compile. For an export audit, use stepdown audit; "
            "see docs/audit.md."
        )
