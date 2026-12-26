"""Check that artifacts saved by the published release load in this checkout.

Run `python tests/upgrade.py save DIR` with the old version installed, then
`python tests/upgrade.py load DIR` with the new one. CI does this on every change.
"""

import json
import random
import sys
from pathlib import Path

import stepdown as sd

SCHEMA = {
    "type": "object",
    "properties": {"team": {"enum": ["billing", "shipping"]}, "urgent": {"type": "boolean"}},
    "required": ["team", "urgent"],
}
ASKS = [
    "refund problem 3",
    "please check my card today",
    "Is the courier late?",
    "delivery question number 12",
    "zebra quantum flute",
]


def fallback(text):
    return "llm"


def rows():
    """Requests that need the exact table, the rules and the model."""
    rng = random.Random(0)
    words = {
        "billing": ["refund", "charge", "invoice", "card"],
        "shipping": ["package", "delivery", "courier", "address"],
    }
    filler = ["please", "today", "my", "check", "late", "problem", "question", "the"]
    out = []
    for _ in range(3000):
        label = rng.choice(list(words))
        text = " ".join([*rng.sample(filler, 3), *rng.sample(words[label], 2)])
        out.append((f"{text} {rng.randrange(900)}", label))
    return out


def compiled():
    flat = rows()
    nested = [(text, json.dumps({"team": y, "urgent": "today" in text})) for text, y in flat]
    options = {"target_error": 0.05, "fallback": fallback, "shadow_rate": 0}
    yield "flat", sd.compile_step("flat", flat, **options)
    yield "nested", sd.compile_step("nested", nested, output_schema=SCHEMA, **options)


def main(action, directory):
    """Save artifacts with their answers, or load them and compare."""
    root = Path(directory)
    if action == "save":
        for name, step in compiled():
            step.save(root / name)
            answers = [[r.answer, r.tier] for r in map(step.route, ASKS)]
            (root / f"{name}.json").write_text(json.dumps(answers))
            print(sd.__version__, name, answers)
        return
    for name in ("flat", "nested"):
        step = sd.load(root / name, fallback=fallback)
        answers = [[r.answer, r.tier] for r in map(step.route, ASKS)]
        assert answers == json.loads((root / f"{name}.json").read_text()), (name, answers)
        assert any(tier != "fallback" for _, tier in answers), name
        print(sd.__version__, name, "loads and gives the same answers")


if __name__ == "__main__":
    main(*sys.argv[1:])
