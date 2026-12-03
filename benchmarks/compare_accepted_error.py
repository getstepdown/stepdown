"""Report actual conditional accepted-test error against targets, beside Stepdown."""

import csv
import json
import os
import statistics
from collections import defaultdict
from pathlib import Path


def read_rows(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))


def metric(rows, key):
    values = [float(r[key]) for r in rows if r.get(key) not in (None, "")]
    if not values:
        return "undefined"
    std = statistics.stdev(values) if len(values) > 1 else 0
    return f"{100 * statistics.mean(values):.2f}% ± {100 * std:.2f}%"


def totals(rows):
    n = sum(int(r["n_cheap"]) for r in rows)
    k = sum(
        round(float(r["cheap_disagreement"]) * int(r["n_cheap"]))
        for r in rows
        if r.get("cheap_disagreement") not in (None, "")
    )
    return k, n, k / n if n else None


def update(root):
    root = Path(root)
    reference = {}
    # The 50-seed reports contain the exact declared 0/1/2 IID reference settings.
    for path in sorted(
        Path(os.getenv("STEPDOWN_STUDY_RESULTS", str(root / "results/dev/r2-overnight"))).glob(
            "*/*/summary.csv"
        )
    ):
        if path.parent.parent.name not in {"a", "b"}:
            continue
        for row in read_rows(path):
            if row.get("method") == "stepdown" and int(row["seed"]) in (0, 1, 2):
                key = (
                    row["dataset"],
                    row["scenario"],
                    int(row["size"]),
                    round(float(row["epsilon"]), 8),
                    int(row["seed"]),
                )
                reference[key] = row
    tracer = {}
    for path in sorted(
        Path(
            os.getenv("STEPDOWN_TRACER_CHECKPOINT_ROOT", str(root / "data/r2/tracer-checkpoints"))
        ).glob("*/*.json")
    ):
        data = json.loads(path.read_text())
        for row in data.get("rows", []):
            key = (
                row["dataset"],
                row["scenario"],
                int(row["size"]),
                round(float(row["epsilon"]), 8),
                int(row["seed"]),
                row["method"],
            )
            tracer[key] = row
    groups = defaultdict(list)
    for key, row in tracer.items():
        groups[key[:-2] + (key[-1],)].append(row)
    records = []
    details = []
    state = os.getenv("STEPDOWN_RUN_STATE")
    complete = bool(state and (Path(state) / "b/summary.json").exists())
    lines = [
        "# TRACER versus Stepdown: actual accepted-test error",
        "",
        "Stage (b): **complete**." if complete else "Stage (b): **in progress / incomplete**.",
        "Core commit: "
        + os.getenv("STEPDOWN_CORE_COMMIT", "historical frozen core; not current main"),
        "",
        "**DEV ONLY — dataset labels as teacher; API $0.** "
        "Results update from completed checkpoints only.",
        "[Per-seed novel-class coverage and wrong-answer rates "
        "for both stress cases](novel-class.md).",
        "A partial panel is not a completed three-seed comparison. The full default TRACER run",
        "was stopped in a pathological gradient-boosting fit; its completed seed-0 IID results",
        "are preserved separately. Recovery profiles use documented skip_candidates=('gbt',)",
        "and a requested-target-only frontier; they are not called unmodified defaults.",
        "",
        "Error means teacher disagreement **among accepted test requests**, "
        "not total-output error.",
        "Mean ± sample std is across defined per-seed rates; zero-acceptance error is undefined.",
        "Stepdown uses the exact same completed seeds, outer pools and requested error budget.",
        "The pooled numerator/denominator is included for auditing. TRACER's parity .99/.97",
        "maps to error 1%/3%. Its .90 default diagnostic has no scheduled Stepdown 10% comparator.",
        "TRACER 0.3.3 internally uses alpha=.1; Stepdown uses delta=.05; confidence levels differ.",
        "CLINC's official full test includes an OOS class-prior shift and is not strict IID.",
        "TRACER 0.3.3 ignores FitConfig.seed: historical stable-order IID repetitions "
        "are one effective split, not three seeds. Stress holdouts can still vary. "
        "New order-seeded profiles explicitly permute paired inputs; model RNG stays 42.",
        "",
    ]
    scenarios = sorted({key[1] for key in groups}, key=lambda s: (s != "iid", s))
    for scenario in scenarios:
        lines += [
            f"## {scenario}"
            + (
                " (official split; CLINC OOS-prior shift)"
                if scenario == "iid"
                else " — shift diagnostic"
            ),
            "",
            "| Dataset / profile | Max accepted error | Seeds | TRACER coverage | "
            "TRACER actual error | Above target | Stepdown coverage | "
            "Stepdown actual error | Above target |",
            "|---|---:|---|---|---|---|---|---|---|",
        ]
        for (dataset, case, size, epsilon, profile), rows in sorted(groups.items()):
            if case != scenario:
                continue
            rows.sort(key=lambda r: r["seed"])
            matched = []
            for row in rows:
                key = (dataset, case, size, epsilon, int(row["seed"]))
                other = reference.get(key)
                if other is not None:
                    if any(str(row[k]) != str(other[k]) for k in ("machine", "cpu", "gpu")):
                        raise ValueError("Cannot compare different machine/provider populations")
                    same_provider = row["onnxruntime_provider"] == other["onnxruntime_provider"]
                    no_model = (
                        other["onnxruntime_provider"] == "not-used" and int(other["n_cheap"]) == 0
                    )
                    if not (same_provider or no_model):
                        raise ValueError("Cannot compare different active ONNX providers")
                    matched.append(other)
            single_split = case == "iid" and not any(r.get("input_order_seeded") for r in rows)
            summarized = rows[:1] if single_split else rows
            eligible = [r for r in summarized if r.get("cheap_disagreement") not in (None, "")]
            exceeded = sum(float(r["cheap_disagreement"]) > epsilon + 1e-12 for r in eligible)
            sd_eligible = [r for r in matched if r.get("cheap_disagreement") not in (None, "")]
            sd_exceeded = sum(float(r["cheap_disagreement"]) > epsilon + 1e-12 for r in sd_eligible)
            rk, rn, rate = totals(summarized)
            sk, sn, sd_rate = totals(matched)
            label = f"{dataset} / {profile}"
            seed_label = f"{len(rows)}/3" + (" (1 effective split)" if single_split else "")
            tcov = (
                f"{float(rows[0]['coverage']):.2%} (one split)"
                if single_split
                else metric(rows, "coverage")
            )
            terr = (
                (
                    "undefined"
                    if rows[0].get("cheap_disagreement") in (None, "")
                    else f"{float(rows[0]['cheap_disagreement']):.2%} (one split)"
                )
                if single_split
                else metric(rows, "cheap_disagreement")
            )
            scov = metric(matched, "coverage") if matched else "not scheduled / pending"
            serr = metric(matched, "cheap_disagreement") if matched else "not scheduled / pending"
            lines.append(
                f"| {label} | {100 * epsilon:.0f}% | {seed_label} | "
                f"{tcov} | {terr} | "
                f"{exceeded}/{len(eligible)} | {scov} | {serr} | "
                f"{sd_exceeded}/{len(sd_eligible)} |"
            )
            records.append(
                dict(
                    dataset=dataset,
                    scenario=case,
                    size=size,
                    epsilon=epsilon,
                    parity_target=1 - epsilon,
                    method=profile,
                    seeds=len(rows),
                    effective_fit_splits=1 if single_split else len(rows),
                    tracer_error_mean=statistics.mean(
                        float(r["cheap_disagreement"]) for r in eligible
                    )
                    if eligible
                    else None,
                    tracer_accepted_errors=rk,
                    tracer_accepted_count=rn,
                    tracer_pooled_error=rate,
                    tracer_exceedances=exceeded,
                    tracer_defined_seeds=len(eligible),
                    stepdown_pooled_error=sd_rate,
                    stepdown_accepted_errors=sk,
                    stepdown_accepted_count=sn,
                    stepdown_exceedances=sd_exceeded,
                    machine=rows[0]["machine"],
                    cpu=rows[0]["cpu"],
                    gpu=rows[0]["gpu"],
                    onnxruntime_provider=rows[0]["onnxruntime_provider"],
                )
            )
            for row in rows:
                other = reference.get((dataset, case, size, epsilon, int(row["seed"])))
                details.append(
                    dict(
                        dataset=dataset,
                        scenario=case,
                        method=profile,
                        seed=row["seed"],
                        epsilon=epsilon,
                        n_cheap=row["n_cheap"],
                        tracer_error=row["cheap_disagreement"],
                        stepdown_error=other.get("cheap_disagreement") if other else None,
                        machine=row["machine"],
                        cpu=row["cpu"],
                        gpu=row["gpu"],
                        onnxruntime_provider=row["onnxruntime_provider"],
                    )
                )
    lines += [
        "",
        "[CLINC150 in-scope versus out-of-scope error split](scope-breakdown.md).",
        "",
        "## Pooled accepted errors / accepted count",
        "",
        "| Dataset / profile / scenario | Error budget | TRACER | Stepdown |",
        "|---|---:|---|---|",
    ]
    for r in records:
        lines.append(
            f"| {r['dataset']} / {r['method']} / {r['scenario']} | {r['epsilon']:.0%} | "
            f"{r['tracer_accepted_errors']}/{r['tracer_accepted_count']} | "
            f"{r['stepdown_accepted_errors']}/{r['stepdown_accepted_count']} |"
        )
    text = "\n".join(lines) + "\n"
    destination = (
        Path(os.getenv("STEPDOWN_COMPARISON_OUTPUT", str(root / "results/r2-vs-tracer")))
        / "accepted-error.md"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix(".tmp")
    tmp.write_text(text)
    tmp.replace(destination)
    output = destination.with_suffix(".json")
    tmp = output.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(
            dict(
                stage_b_complete=complete,
                core_commit=os.getenv("STEPDOWN_CORE_COMMIT", "historical"),
                results=records,
                per_seed=details,
                api_cost_usd=0,
            ),
            indent=2,
        )
        + "\n"
    )
    tmp.replace(output)
    if os.getenv("STEPDOWN_COMPARISON_FILE"):
        public = Path(os.environ["STEPDOWN_COMPARISON_FILE"])
        public.write_text(text)
    from benchmarks.novel_stress import update as update_novel

    update_novel(root)
    from benchmarks.scope_breakdown import update as update_scope

    update_scope(root)
    return records


if __name__ == "__main__":
    update(Path(__file__).resolve().parents[1])
