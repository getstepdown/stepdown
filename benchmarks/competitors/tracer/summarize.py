"""Summarize only completed, matched outer settings; retain wins/losses and failures."""

import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

from benchmarks.metrics import interval
from benchmarks.reporting import plt

ROOT = Path(__file__).resolve().parents[3]


def main():
    groups = defaultdict(list)
    for base in ("r2-vs-tracer", "r2-generalization"):
        for path in (ROOT / "results/dev" / base).glob("*/summary.csv"):
            if "scale" in path.parent.name:
                continue
            with path.open() as handle:
                rows = list(csv.DictReader(handle))
            for row in rows:
                key = (
                    row["dataset"],
                    row["scenario"],
                    int(row["size"]),
                    round(float(row["epsilon"]), 6),
                    row["method"],
                )
                # Avoid double-counting a seed reused by full-size and matrix studies.
                if not any(r["seed"] == row["seed"] for r in groups[key]):
                    groups[key].append(row)
    out = ROOT / "results/r2-vs-tracer"
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Round-two matched comparison — development only",
        "",
        "Status: **in progress**; no unmeasured competitor cell is inferred.",
        "Teacher: dataset labels; API $0. Common BGE-small features; not the paper encoder.",
        "Target rates are finite-test diagnostics, not population failure probabilities.",
        "BARGAIN targets total batch error; its accepted-only rate is not its guarantee.",
        "",
        "| Dataset | Scenario | Logs | epsilon / 1-parity | Method | Seeds | "
        "Coverage mean ± std | Cheap error mean ± std | Exceedance / accepted seeds | CP95 |",
        "|---|---|---:|---:|---|---:|---|---|---|---|",
    ]
    fig, ax = plt.subplots(figsize=(8, 5))
    aggregates = []
    for key, rows in sorted(groups.items()):
        dataset, scenario, size, eps, method = key
        coverage = [float(r["coverage"]) for r in rows]
        errors = [
            float(r["cheap_disagreement"])
            for r in rows
            if r.get("cheap_disagreement") not in ("", None)
        ]
        selected = [r for r in rows if r.get("observed_test_exceedance") not in ("", None)]
        k = sum(int(r["observed_test_exceedance"]) for r in selected)
        n = len(selected)
        lo, hi = interval(k, n)

        def avg(v):
            return (
                f"{statistics.mean(v):.4f} ± {statistics.stdev(v) if len(v) > 1 else 0:.4f}"
                if v
                else "undefined"
            )

        ci = f"[{lo:.3f}, {hi:.3f}]" if lo is not None else "undefined"
        lines.append(
            f"| {dataset} | {scenario} | {size} | {eps} | {method} | {len(rows)} | "
            f"{avg(coverage)} | {avg(errors)} | {k}/{n} | {ci} |"
        )
        aggregates.append(
            dict(
                dataset=dataset,
                scenario=scenario,
                size=size,
                epsilon=eps,
                method=method,
                seeds=len(rows),
                coverage_mean=statistics.mean(coverage),
                cheap_error_mean=statistics.mean(errors) if errors else None,
                exceedances=k,
                accepted_seeds=n,
                cp95=[lo, hi],
            )
        )
        if scenario == "iid" and errors:
            ax.scatter(
                statistics.mean(errors),
                statistics.mean(coverage),
                label=f"{dataset}/{method}/{size}/{eps}",
                s=15,
            )
    lines += [
        "",
        "## Reading wins and losses",
        "",
        "Match dataset, scenario, size and seeds, with real accepted error beside coverage.",
        "A higher-coverage point at a higher error rate is a tradeoff, not an equal-error win.",
        "Missing competitor runs leave the winner unmeasured; author results are not substituted.",
        "Reports retain compile time, route latency, artifact bytes, failures and teacher error.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    (out / "aggregate.json").write_text(json.dumps(aggregates, indent=2) + "\n")
    ax.set(
        xlabel="Measured disagreement on accepted test traffic",
        ylabel="Cheap coverage",
        title="IID completed cells — dataset labels, dev only",
    )
    if groups:
        ax.legend(fontsize=4, loc="best")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(out / ("coverage-vs-real-error." + ext))
    plt.close(fig)


if __name__ == "__main__":
    main()
