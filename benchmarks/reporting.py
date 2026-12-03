"""Aggregate-only reports and plots. Raw text never enters these artifacts."""

import csv
import json
import os
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path

from .metrics import interval
from .plots import plt as plt  # public compatibility for older plot scripts
from .plots import write_plots
from .scoring import row_exclusion, scored


def write(rows, directory, metadata):
    """Publish complete individual files atomically; metadata is the commit marker."""
    directory = Path(directory)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".report-", dir=directory.parent) as scratch:
        staging = Path(scratch)
        _write(rows, staging, metadata)
        directory.mkdir(parents=True, exist_ok=True)
        files = sorted(staging.iterdir(), key=lambda p: p.name == "metadata.json")
        for path in files:
            os.replace(path, directory / path.name)


def _write(rows, directory, metadata):
    original_rows = rows
    dataset = metadata.get("dataset")
    if dataset == "goemotions":
        raise ValueError(
            "GoEmotions: multi-label not supported yet; archive outside scored results"
        )
    metadata = dict(metadata)
    scenario_exclusions = metadata.get("scenario_exclusions", [])
    for row in rows:
        for item in scenario_exclusions:
            if (
                row["scenario"] == item["scenario"]
                and int(row["seed"]) == int(item["seed"])
                and row_exclusion(item, dataset)
                and not row_exclusion(row, dataset, scenario_exclusions)
            ):
                raise ValueError(
                    "Scenario exclusion metadata contradicts a scored row: "
                    f"{row['scenario']} seed={row['seed']}; guard failures cannot be dropped"
                )
    excluded = [r for r in rows if row_exclusion(r, dataset, scenario_exclusions)]
    rows = scored(rows, dataset, scenario_exclusions)
    metadata["unscored_rows"] = max(len(excluded), metadata.get("unscored_rows", 0))
    if excluded:
        fields = sorted(
            {key for row in original_rows for key in row} | {"scoring_status", "scoring_reason"}
        )
        with (Path(directory) / "unscored.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(
                dict(
                    r,
                    scoring_status="N/A",
                    scoring_reason=row_exclusion(r, dataset, scenario_exclusions),
                )
                for r in excluded
            )
    # Remove only failures belonging to count-based exclusions; keep other seeds/sizes.
    prefixes = [
        f"{item['scenario']} seed={item['seed']} "
        for item in scenario_exclusions
        if row_exclusion(item, dataset)
    ]
    prefixes += [
        f"{r['scenario']} seed={r['seed']} logs={r['size']} epsilon={r['epsilon']}:"
        for r in excluded
    ]
    failures = metadata.get("stress_failures", [])
    unscored_failures = [f for f in failures if any(f.startswith(p) for p in prefixes)]
    metadata["unscored_stress_failures"] = sorted(
        set(metadata.get("unscored_stress_failures", []) + unscored_failures)
    )
    metadata["stress_failures"] = [f for f in failures if f not in unscored_failures]
    identities = {r.get("machine_id") for r in rows if r.get("machine_id")}
    if len(identities) > 1:
        raise ValueError("Cannot combine machines in one study")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    with (directory / "summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (directory / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    groups = defaultdict(list)
    for row in rows:
        key = (row["scenario"], row["size"], row["epsilon"], row["method"])
        groups[key].append(row)
    provenance_fields = {
        key: rows[0][key]
        for key in ("machine_id", "machine", "cpu", "gpu", "onnxruntime_provider")
        if key in rows[0]
    }
    aggregates = []
    for (scenario, size, epsilon, method), group in sorted(groups.items()):
        aggregate = {
            "scenario": scenario,
            "size": size,
            "epsilon": epsilon,
            "method": method,
            "seeds": len(group),
            **provenance_fields,
        }
        eligible = [
            r["observed_test_exceedance"]
            for r in group
            if r["observed_test_exceedance"] is not None
        ]
        aggregate["observed_bound_violation_proxy_rate"] = (
            statistics.mean(eligible) if eligible else None
        )
        aggregate["eligible_seeds"] = len(eligible)
        aggregate["population_bound_violation_rate"] = (
            None  # not inferable from finite shared test data
        )
        for field in fields:
            if field in {"seed", "size", "epsilon", "observed_test_exceedance"}:
                continue
            values = [r.get(field) for r in group if isinstance(r.get(field), (int, float))]
            if values:
                aggregate[field + "_mean"] = statistics.mean(values)
                aggregate[field + "_std"] = statistics.stdev(values) if len(values) > 1 else 0.0
        aggregates.append(aggregate)
    with (directory / "aggregate.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=sorted({k for row in aggregates for k in row}),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(aggregates)
    lines = [
        "# Benchmark summary",
        "",
        "**DEV ONLY — not headline evidence.**"
        if not metadata["headline_eligible"]
        else "**Real-teacher/core run; review methodology and failures before publication.**",
        "",
        "Machine: `"
        + json.dumps(metadata.get("hardware", {}), sort_keys=True)
        + "`; providers: "
        + str(metadata.get("onnxruntime_providers", [])),
        "",
        metadata.get("evaluation_population", "See dataset/split provenance for population scope."),
        "",
        f"Teacher: `{metadata['teacher']}`. "
        f"Kind: `{metadata.get('teacher_kind', 'dataset-labels')}`.",
        f"API spend: ${metadata.get('api_cost_usd', 0):.2f}. "
        "Local hardware, electricity and operator time are not priced.",
        "A pilot is not a release-quality generalization claim.",
        "",
        "Savings are a deployment cost model. Latency uses cached offline teacher lookups.",
        "Observed exceedance is a finite-test diagnostic, not a population-bound violation.",
        "The same test set and overlapping logs make seeds dependent; intervals are descriptive.",
        "",
        "| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | "
        "Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | "
        "Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |",
        "|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]

    def avgstd(values):
        return (
            (
                f"{statistics.mean(values):.4f} ± "
                f"{statistics.stdev(values) if len(values) > 1 else 0:.4f}"
            )
            if values
            else "undefined"
        )

    for (scenario, size, epsilon, method), group in sorted(groups.items()):
        eligible = [
            r["observed_test_exceedance"]
            for r in group
            if r["observed_test_exceedance"] is not None
        ]
        errors = [r["cheap_disagreement"] for r in group if r["cheap_disagreement"] is not None]
        exceed = f"{sum(eligible)}/{len(eligible)}" if eligible else "undefined (0 accepted)"
        lo, hi = interval(sum(eligible), len(eligible))
        ci = f"[{lo:.3f}, {hi:.3f}]" if lo is not None else "undefined"
        lines.append(
            f"| {scenario} | {size} | {epsilon} | {method} | {len(group)} | "
            f"{avgstd([r['coverage'] for r in group])} | "
            f"{avgstd(errors)} | {avgstd([r['teacher_error'] for r in group])} | "
            f"{exceed} | {ci} | "
            f"{avgstd([r['teacher_calls_avoided_fraction'] for r in group])} | "
            f"{avgstd([r['modeled_savings'] for r in group if r['modeled_savings'] is not None])} |"
        )
    for item in metadata.get("scenario_exclusions", []):
        lines.append(
            f"\n**N/A:** {item['scenario']} seed={item['seed']}: {item['reason']}; "
            f"held out={item['held_out_classes']}; all seeds hid the same class="
            f"{item['same_class_held_out_across_seeds']}. Excluded from scores and plots."
        )
    for failure in metadata.get("stress_failures", []):
        lines.append("\n**FAILED guard:** " + failure)
    checkpoint = [
        r
        for r in rows
        if r["scenario"] == "iid"
        and r["method"] == "stepdown"
        and r["size"] >= 10000
        and r["epsilon"] == 0.01
    ]
    if checkpoint:
        lines.append(
            "\nCheckpoint (dev only): "
            + metadata["dataset"]
            + ", >=10k logs, epsilon 1%: coverage "
            + avgstd([r["coverage"] for r in checkpoint])
        )
    (directory / "summary.md").write_text("\n".join(lines) + "\n")
    write_plots(rows, directory, metadata)
