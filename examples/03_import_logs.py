"""Compile an existing JSONL export containing input/output strings.
Cost: $0, offline. Runtime: typically <10 seconds with the generated demo log.
Usage: python examples/03_import_logs.py [path/to/logs.jsonl]
Without a path, creates a temporary synthetic export; never modifies your logs.
"""

import argparse
import json
import tempfile
from pathlib import Path

from _bootstrap import fake_teacher, pairs, sd


def read_pairs(path):
    records = []
    with Path(path).open() as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row.get("input"), str) or not isinstance(row.get("output"), str):
                raise TypeError(f"Line {line_number}: input/output must be strings")
            records.append((row["input"], row["output"]))
    if not records:
        raise ValueError("Export is empty")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="?")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="stepdown-import-") as directory:
        source = Path(args.logs) if args.logs else Path(directory) / "export.jsonl"
        if not args.logs:
            source.write_text(
                "".join(json.dumps({"input": x, "output": y}) + "\n" for x, y in pairs())
            )
        step = sd.Step(
            name="imported",
            fn=fake_teacher,
            store=str(Path(directory) / "imported.jsonl"),
        )
        step.record(read_pairs(source))
        compiled = step.compile(
            target_error=0.02,
            confidence=0.95,
            calib_fraction=0.3,
            shadow_rate=0.0,
            seed=0,
        )
        print(compiled.report.to_markdown())
        print("Imported records:", len(step.store))
        print("Route:", compiled.route("bug ticket reference 1"))


if __name__ == "__main__":
    main()
