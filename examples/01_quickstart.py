"""Wrap → record → compile → route → save → load.
Cost: $0, offline. Runtime: normally <60 seconds, including cold library imports.
Runs against the installed core and asserts a certified local answer.
"""

import tempfile
from pathlib import Path

from _bootstrap import fake_teacher, pairs, sd


def main():
    with tempfile.TemporaryDirectory(prefix="stepdown-example-") as directory:
        step = sd.Step(
            name="ticket-intent",
            fn=fake_teacher,
            store=str(Path(directory) / "tickets.jsonl"),
        )
        print("Wrapped teacher:", step("refund ticket please"))
        step.record(pairs())
        compiled = step.compile(
            target_error=0.02,
            confidence=0.95,
            calib_fraction=0.3,
            shadow_rate=0.0,
            seed=0,
        )
        print(compiled.report.to_markdown())
        assert compiled.route("shipping ticket status").tier != "fallback"
        print("Route:", compiled.route("shipping ticket status"))
        artifact = str(Path(directory) / "artifact")
        compiled.save(artifact)
        restored = sd.load(artifact, fallback=fake_teacher)
        assert restored("refund ticket please") == compiled("refund ticket please")
        print("Saved and reloaded successfully.")


if __name__ == "__main__":
    main()
