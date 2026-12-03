"""Aggregate saved stage-a calibration evidence without rerunning or retuning models."""

import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path

from benchmarks.datasets import load
from benchmarks.metrics import interval

ROOT = Path(__file__).resolve().parents[1]


def main():
    raw = ROOT / "data/r2/overnight/private-raw"
    source = ROOT / "results/dev/r2-overnight/a"
    out = ROOT / "results/dev/r2-stage-a-diagnostics"
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for dataset in ("banking77", "clinc150"):
        rows = list(csv.DictReader((source / (dataset + "-scale") / "summary.csv").open()))
        meta = json.loads((source / (dataset + "-scale") / "metadata.json").read_text())
        reports = {}
        for p in (raw / ("r2-overnight-a-" + dataset + "-scale")).glob("*-compile-report.json"):
            report = json.loads(p.read_text())
            reports[report["seed"], report["target_error"]] = report
        zeros = []
        for row in rows:
            if float(row["epsilon"]) != 0.01 or float(row["coverage"]) != 0:
                continue
            report = reports[int(row["seed"]), 0.01]
            warning = next(w for w in report["warnings"] if "first failed test" in w)
            match = re.search(r"\(([\d,]+) accepted, upper limit ([\d.]+)%", warning)
            zeros.append(
                dict(
                    seed=int(row["seed"]),
                    first_test_accepted=int(match[1].replace(",", "")),
                    first_test_upper_display_percent=float(match[2]),
                    thresholds=report["thresholds"],
                    code_enabled=report["code_enabled"],
                    warnings=report["warnings"],
                )
            )
        budget = {}
        for eps in (0.01, 0.03):
            selected = [r for r in rows if float(r["epsilon"]) == eps]
            eligible = [r for r in selected if r["cheap_disagreement"] != ""]
            k = sum(int(r["observed_test_exceedance"]) for r in eligible)
            thresholds = Counter(
                "disabled"
                if reports[int(r["seed"]), eps]["thresholds"] is None
                else json.dumps(reports[int(r["seed"]), eps]["thresholds"], sort_keys=True)
                for r in selected
            )
            budget[str(eps)] = dict(
                seeds=len(selected),
                accepted_seeds=len(eligible),
                exceedances=k,
                descriptive_cp95=interval(k, len(eligible)),
                coverage_mean=statistics.mean(float(r["coverage"]) for r in selected),
                coverage_std=statistics.stdev(float(r["coverage"]) for r in selected),
                selected_threshold_counts=dict(thresholds),
            )
        by = {(int(r["seed"]), float(r["epsilon"])): r for r in rows}
        deltas = [
            float(by[s, 0.03]["coverage"]) - float(by[s, 0.01]["coverage"]) for s in range(50)
        ]
        data[dataset] = dict(
            hardware=meta["hardware"],
            onnxruntime_providers=meta["onnxruntime_providers"],
            core_source_sha256=meta["core_source_sha256"],
            zero_seeds_at_one_percent=zeros,
            budgets=budget,
            three_minus_one_coverage_mean=statistics.mean(deltas),
            paired_lower=sum(d < 0 for d in deltas),
            paired_equal=sum(d == 0 for d in deltas),
            paired_higher=sum(d > 0 for d in deltas),
        )
    train, test, _ = load("clinc150")
    population = dict(
        train_total=len(train),
        train_oos=sum(y == "oos" for _, y in train),
        test_total=len(test),
        test_oos=sum(y == "oos" for _, y in test),
    )
    data["clinc150"]["official_split_population"] = population
    (out / "summary.json").write_text(json.dumps(data, indent=2) + "\n")
    lines = [
        "# Stage (a): coverage instability and non-monotonicity",
        "",
        "**Dev only, label-as-teacher.** 50 fixed seeds per setting; no model was retuned.",
        "Core: pinned PR #27 candidate efdb948e, Apple M5 Pro, two CPU threads, "
        "CPUExecutionProvider.",
        "This is separate from the older five-seed merged-core, outer-shuffled result.",
        "",
        "## Banking77: 11/50 seeds have zero coverage at epsilon 1%",
        "",
        "Seeds: "
        + ", ".join(str(r["seed"]) for r in data["banking77"]["zero_seeds_at_one_percent"])
        + ".",
        "Every zero seed has code_enabled=false and thresholds=null. Training folds screen out the",
        "code tier; the first independent model certification test fails, so fixed_sequence stops",
        "before any threshold pair is certified. Runtime then falls back on every request. This is",
        "a certification/power failure, not evidence that every classifier prediction was wrong.",
        "",
        "With delta=.05, even zero disagreements require at least 299 accepted certification",
        "requests at a 1% budget. Seeds 3/4/22/45 start with 298/260/289/274 accepted requests,",
        "so they cannot pass even with zero errors. The other seven first tests also exceed the",
        "1% upper-bound threshold. Displayed 1.00% can still be strictly above 1% before rounding.",
        "",
        "| Seed | First-test accepted | Upper limit as logged |",
        "|---:|---:|---:|",
    ]
    for row in data["banking77"]["zero_seeds_at_one_percent"]:
        lines.append(
            f"| {row['seed']} | {row['first_test_accepted']} | "
            f"{row['first_test_upper_display_percent']:.2f}% |"
        )
    lines += [
        "",
        "Seed 2 illustrates the cliff: its first test accepts 891 requests but its upper",
        "limit is 1.02%; no earlier pair passed, so deployment coverage becomes zero.",
        "Training-only projected power chooses a start but is imperfect on a finite independent",
        "certification sample. Seeded train, novelty-reference and certification partitions change",
        "both the plan and its test. We have identified the recorded failure mechanism; a",
        "counterfactual start-policy ablation has not been run. Do not bypass the first failure",
        "using the same certification labels: that would require a valid new testing procedure.",
        "",
        "## CLINC150: epsilon 3% uses a different, stricter novelty policy",
        "",
        f"Mean coverage is {data['clinc150']['budgets']['0.01']['coverage_mean']:.2%} at 1% "
        f"versus {data['clinc150']['budgets']['0.03']['coverage_mean']:.2%} at 3%.",
        "Coverage falls in 49 paired seeds and ties at zero in seed 43. Mean change: "
        "-6.635 percentage points.",
        "",
        "semantic_candidates() changes the policy family with epsilon. The training unknown-class",
        "allowance shrinks from .05-.01=.04 to .05-.03=.02 (worst-fold .05 to .03). At epsilon",
        ">=.03, novelty_only=true removes confidence compensation when choosing that "
        "novelty floor.",
        "Thus increasing epsilon does not simply loosen one nested acceptance set. At 3%, all 49",
        "enabled CLINC models select confidence=0 with novelty floors .40-.55. Most 1% models",
        "instead use novelty .35 and high confidence. The stricter novelty-only filter can reject",
        "more test traffic than dropping the confidence gate recovers. Monotonic coverage is not",
        "guaranteed by this heuristic. This explanation is supported by source and "
        "saved thresholds;",
        "a controlled gate ablation has not been run and no thresholds were tuned on these tests.",
        "",
        "Seed 0: (confidence .925, novelty .35) at 1% becomes (0, .45) at 3%;",
        "certification coverage falls from 2085/3393 (61.45%) to 1872/3393 (55.17%).",
        "The independent test coverage likewise falls from 41.56% to 36.71%.",
        "",
        "## Important CLINC population correction",
        "",
        f"The loader includes {population['train_oos']}/{population['train_total']} OOS training "
        f"rows ({population['train_oos'] / population['train_total']:.2%}) but "
        f"{population['test_oos']}/{population['test_total']} OOS test rows "
        f"({population['test_oos'] / population['test_total']:.2%}).",
        "The historical scenario string iid denotes the official full split, not a verified",
        "identically distributed sample. The OOS class-prior shift must be stated in interpreting",
        "this panel. Do not turn its seed exceedance rate into a population-guarantee "
        "failure rate.",
        "The separate clinc-oos scenario removes OOS training entirely and is another stress case.",
        "",
        "## Accepted-test exceedance warning",
        "",
        "At 1%, Banking77 exceeds the test-error target in 7/39 seeds with accepted traffic;",
        "11/50 have undefined accepted-path error because nothing is accepted. CLINC exceeds",
        "in 9/49, with one undefined seed. At 3%, observed exceedances are 0/50 and 0/49.",
        "These are finite-test diagnostics using a shared test set, not identified population",
        "bound violations. Their descriptive CP intervals and all threshold counts are "
        "in summary.json.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print(out)


if __name__ == "__main__":
    main()
