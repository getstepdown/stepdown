"""Summarize independently completed overnight studies; no extrapolated results."""

import argparse
import csv
import json
import os
import statistics
from pathlib import Path

from benchmarks.metrics import interval


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--results", type=Path, required=True)
    a = p.parse_args()
    study_root = Path(os.getenv("STEPDOWN_STUDY_RESULTS", str(a.results / "dev/r2-overnight")))
    sources = [
        p for p in sorted(study_root.glob("*/*/summary.csv")) if p.parent.parent.name != "unscored"
    ]
    if not sources:
        raise ValueError("No scored study artifacts to summarize")
    # A post-hoc report uses the measured machine, not the report writer's host.
    hardware = json.loads((sources[0].parent / "metadata.json").read_text())["hardware"]
    lines = [
        "# Overnight results — dev only, label-as-teacher",
        "",
        "Machine: `" + json.dumps(hardware, sort_keys=True) + "`",
        "",
        "Stage timings below sum all attempts, including crashes and retries.",
        "Historical stable-order TRACER IID seed labels repeat one fixed internal split; "
        "zero std is not three-seed stability. Order-seeded profiles are separate.",
        "",
        "| Stage | Outcome | Attempt wall seconds |",
        "|---|---|---:|",
    ]
    attempts = []
    status = (a.state / "STATUS.txt").read_text()
    for stage in os.getenv("STEPDOWN_STAGES", "a b c").split():
        marker = a.state / stage / "summary.json"
        outcome = "completed" if marker.exists() else "in progress / incomplete; inspect STATUS.txt"
        if marker.exists() and json.loads(marker.read_text()).get("failures"):
            outcome += " with scientific failures"
        seconds = 0
        for line in status.splitlines():
            if f"stage {stage} attempt " in line and "ended: rc=" in line:
                seconds += int(line.rsplit("seconds=", 1)[1])
        lines.append(f"| {stage} | {outcome} | {seconds} |")
        attempts.append(dict(stage=stage, outcome=outcome, seconds=seconds))
    lines += [
        "",
        "Scoring correction: two-class unseen-class cases are N/A (all "
        "seeds hid the same class: spam / positive). GoEmotions is "
        "unscored: multi-label not supported yet. Original process exit "
        "codes below remain historical; invalid cases are not scored failures.",
        "",
    ]
    lines += [
        "",
        "Observed accepted-test exceedances are finite-test diagnostics, not proven",
        "population-bound violations. CP intervals are descriptive over seeds sharing",
        "a fixed test set; no acceptance gives undefined conditional error.",
        "",
        "| Study / method | epsilon | Seeds | Threads | Coverage mean ± std | "
        "Accepted-test error mean | Exceedances / accepted seeds | Descriptive CP95 |",
        "|---|---:|---:|---:|---|---:|---|---|",
    ]
    records = []
    active_providers = set()
    for file in sources:
        if file.parent.parent.name == "unscored":
            continue
        rows = list(csv.DictReader(file.open()))
        source_metadata = json.loads((file.parent / "metadata.json").read_text())
        source_hardware = source_metadata["hardware"]
        physical_keys = ("hostname", "system", "architecture", "cpu", "logical_cpus", "gpu")
        if any(source_hardware[key] != hardware[key] for key in physical_keys):
            raise ValueError(f"Physical machine mismatch in study {file}")
        if len({row.get("machine_id") for row in rows}) != 1:
            raise ValueError(f"Mixed machine identities within study {file}")
        threads = source_hardware["threads"]["OMP_NUM_THREADS"]
        active_providers.update(row.get("onnxruntime_provider", "not-recorded") for row in rows)
        groups = {}
        for row in rows:
            if row.get("scenario") != "iid":
                continue
            key = (
                row.get("method", "tracer"),
                row.get("epsilon", row.get("target", "?")),
                row.get("size", "all"),
            )
            groups.setdefault(key, []).append(row)
        for (method, eps, size), group in groups.items():
            repetitions = len(group)
            legacy_fixed = method.startswith("tracer") and "order-seeded" not in method
            if legacy_fixed:
                group = group[:1]
            coverage = [float(row["coverage"]) for row in group]
            errors = [
                float(row["cheap_disagreement"])
                for row in group
                if row.get("cheap_disagreement") not in (None, "")
            ]
            eligible = [
                row for row in group if row.get("observed_test_exceedance") not in (None, "")
            ]
            k = sum(int(row["observed_test_exceedance"]) for row in eligible)
            n = len(eligible)
            low, high = interval(k, n)
            sd = statistics.stdev(coverage) if len(coverage) > 1 else 0
            name = file.parent.name + "/" + method + "/" + str(size)
            if legacy_fixed:
                name += f" (one effective split; {repetitions} recorded repetitions)"
            err = f"{statistics.mean(errors):.4f}" if errors else "undefined"
            ci = f"[{low:.4f}, {high:.4f}]" if n else "undefined"
            lines.append(
                f"| {name} | {eps} | {len(group)} | {threads} | "
                f"{statistics.mean(coverage):.4f} ± {sd:.4f} | "
                f"{err} | {k}/{n} | {ci} |"
            )
            records.append(
                dict(
                    study=name,
                    onnxruntime_providers=sorted(
                        {row.get("onnxruntime_provider") for row in group}
                    ),
                    coverage_mean=statistics.mean(coverage),
                    coverage_std=sd,
                    accepted_test_error_mean=statistics.mean(errors) if errors else None,
                    epsilon=eps,
                    seeds=len(group),
                    accepted_seeds=n,
                    exceedances=k,
                    cp95=[low, high],
                    hardware=source_hardware,
                )
            )
    lines += [
        "",
        "Active ONNX providers observed in completed reports: " + str(sorted(active_providers)),
        "",
        "## Errors and scientific failures",
        "",
    ]
    lines += [
        line for line in status.splitlines() if "ERROR" in line or "scientific failures=" in line
    ]
    (a.state / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    (a.state / "summary.json").write_text(
        json.dumps(
            dict(
                hardware=hardware,
                onnxruntime_providers=sorted(active_providers),
                stages=attempts,
                studies=records,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
