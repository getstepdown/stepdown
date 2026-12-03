#!/usr/bin/env python3
"""Build a plainly labeled partial/final index from existing aggregate files only."""

import csv
import json
import statistics
from pathlib import Path

from benchmarks.metrics import interval

ROOT = Path(__file__).resolve().parents[1]


def main(root=ROOT):
    source = root / "results/dev/r2-generalization"
    out = root / "results/r2-generalization"
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Round-two generalization — development only",
        "",
        "Status: **in progress** until every requested matrix and scale job is present.",
        "Teacher: dataset labels; no LLM-headline claim. API spend $0. AG News is",
        "excluded because its source license remains unknown. No matrix cell is inferred.",
        "",
        "| Study | Dataset | Status | Table |",
        "|---|---|---|---|",
    ]
    scale = []
    for path in sorted(source.glob("*/metadata.json")):
        meta = json.loads(path.read_text())
        rel = path.parent.relative_to(root / "results")
        status = (
            "FAILED stress guard" if meta.get("stress_failures") else "completed selected configs"
        )
        lines.append(
            f"| {path.parent.name} | {meta['dataset']} | {status} | "
            f"[full report](../{rel}/summary.md) |"
        )
        if "scale" in path.parent.name:
            with (path.parent / "summary.csv").open() as handle:
                rows = list(csv.DictReader(handle))
            for eps in sorted({r["epsilon"] for r in rows}):
                selected = [
                    r
                    for r in rows
                    if r["method"] == "stepdown" and r["scenario"] == "iid" and r["epsilon"] == eps
                ]
                eligible = [r for r in selected if r["observed_test_exceedance"] != ""]
                k = sum(int(r["observed_test_exceedance"]) for r in eligible)
                n = len(eligible)
                lo, hi = interval(k, n)
                scale.append(
                    dict(
                        dataset=meta["dataset"],
                        epsilon=eps,
                        total_seeds=len(selected),
                        accepted_seeds=n,
                        exceedances=k,
                        rate=k / n if n else None,
                        cp95_low=lo,
                        cp95_high=hi,
                        coverage_mean=statistics.mean(float(r["coverage"]) for r in selected),
                        coverage_std=statistics.stdev(float(r["coverage"]) for r in selected)
                        if len(selected) > 1
                        else 0,
                    )
                )
    lines += [
        "",
        "## Scale study: observed accepted-test disagreement above epsilon",
        "",
        "These are **finite-test exceedances**, not identified population-bound violations.",
        "The CP interval is descriptive: seeds reuse a fixed corpus and held-out test set.",
        "No accepted traffic gives undefined error; its seeds are excluded from the conditional",
        "denominator and explicitly counted below. Lexical-only scale results cannot certify",
        "the embedding configuration. A population failure probability <=delta is not established.",
        "",
        "| Dataset | epsilon | Seeds | Accepted seeds | Exceedances | Rate | "
        "Descriptive CP95 | Coverage mean ± std |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in scale:
        rate = f"{r['rate']:.4f}" if r["rate"] is not None else "undefined"
        ci = (
            f"[{r['cp95_low']:.4f}, {r['cp95_high']:.4f}]"
            if r["cp95_low"] is not None
            else "undefined"
        )
        lines.append(
            f"| {r['dataset']} | {r['epsilon']} | {r['total_seeds']} | "
            f"{r['accepted_seeds']} | {r['exceedances']} | {rate} | {ci} | "
            f"{r['coverage_mean']:.4f} ± {r['coverage_std']:.4f} |"
        )
    target = out / "summary.md"
    # Preserve the reviewed five-seed finding while subsequent jobs add tables.
    # It is a measured full-size study, not a placeholder or selected-seed claim.
    marker = "## First completed full-size study:"
    prior = target.read_text() if target.exists() else ""
    if marker in prior:
        lines.extend(["", marker + prior.split(marker, 1)[1]])
    target.write_text("\n".join(lines) + "\n")
    (out / "scale-summary.json").write_text(json.dumps(scale, indent=2) + "\n")


if __name__ == "__main__":
    main()
