"""Shadow a teacher whose labels drift; observe cheap tiers falling back.
Cost: $0, synthetic offline teacher. Runtime: normally <15 seconds.
Uses the merged core monitor; no API credentials or provider calls.
This bounded demonstration does not establish a distribution-shift guarantee.
"""

import tempfile
import time
from pathlib import Path

from _bootstrap import fake_teacher, pairs, sd


def main():
    drift = False

    def teacher(text):
        return "other" if drift else fake_teacher(text)

    with tempfile.TemporaryDirectory(prefix="stepdown-monitor-") as directory:
        step = sd.Step(name="drift-demo", fn=teacher, store=str(Path(directory) / "logs.jsonl"))
        step.record(pairs(3000))
        compiled = step.compile(
            target_error=0.1,
            confidence=0.95,
            calib_fraction=0.3,
            shadow_rate=1.0,
            seed=0,
        )
        probe = "refund ticket reference 500"
        before = compiled.route(probe)
        print("Before drift:", before)
        if before.tier == "fallback":
            raise RuntimeError(
                "No cheap tier accepted the probe; cannot demonstrate auto-disable. "
                "Inspect the compile report for disabled tiers and warnings."
            )
        for _ in range(600):
            assert compiled.route(probe).tier != "fallback", "Healthy tier disabled"
        print("Healthy phase: 600 shadow checks, tier remains enabled.")
        drift = True
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            result = compiled.route(probe)
            if result.tier == "fallback":
                assert result.answer == "other"
                print("After disagreement monitoring disabled the accepting tier:", result)
                return
            time.sleep(0.05)  # allow asynchronous checks to finish
        raise RuntimeError(
            "Auto-disable not observed in 8 seconds; inspect shadow counts and monitor windows."
        )


if __name__ == "__main__":
    main()
