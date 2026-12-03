"""Classify CSV rows with the core route_batch API, preserving order.
Cost: $0, fake teacher. Runtime: normally <60s.
"""

import csv
import tempfile
from pathlib import Path

from _bootstrap import fake_teacher, pairs, sd


def main():
    compiled = sd.compile_step(
        name="csv",
        records=pairs(3000),
        fallback=fake_teacher,
        target_error=0.02,
        shadow_rate=0,
        seed=0,
    )
    with tempfile.TemporaryDirectory(prefix="stepdown-csv-") as directory:
        source = Path(directory) / "input.csv"
        target = Path(directory) / "output.csv"
        with source.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["text"])
            writer.writeheader()
            writer.writerows(
                dict(text=t)
                for t in ("refund ticket please", "shipping ticket status", "bug report")
            )
        with source.open() as handle:
            rows = list(csv.DictReader(handle))
        routed = compiled.route_batch([row["text"] for row in rows])
        with target.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["text", "label", "tier"])
            writer.writeheader()
            for row, result in zip(rows, routed):
                writer.writerow(dict(row, label=result.answer, tier=result.tier))
        assert [r.answer for r in routed] == ["refund", "shipping", "bug"]
        print("Core route_batch preserves CSV order, fake teacher, API $0.")


if __name__ == "__main__":
    main()
