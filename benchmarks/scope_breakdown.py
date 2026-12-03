"""Aggregate existing CLINC request logs and explicitly labelled reviewer refits."""

import json
import os
import re
from pathlib import Path

from benchmarks.novel_stress import raw_records


def split_records(records):
    result = {}
    for scope in ("in_scope", "out_of_scope"):
        subset = [r for r in records if (r["truth"] == "oos") == (scope == "out_of_scope")]
        accepted = [r for r in subset if r["tier"] != "fallback"]
        errors = sum(r["answer"] != r["truth"] for r in accepted)
        result[scope] = dict(
            total=len(subset),
            accepted=len(accepted),
            errors=errors,
            coverage=len(accepted) / len(subset) if subset else None,
            accepted_error=errors / len(accepted) if accepted else None,
        )
    return result


def update(root):
    root = Path(root)
    out = Path(os.getenv("STEPDOWN_COMPARISON_OUTPUT", str(root / "results/r2-vs-tracer")))
    if "main-dc2acf0" not in str(out):
        return
    evidence = json.loads(
        (root / "results/review-evidence/stage-bc-dc2acf0/tracer-scope-refit.json").read_text()
    )
    checkpoints = Path(os.environ["STEPDOWN_TRACER_CHECKPOINT_ROOT"])
    original = [
        row
        for p in checkpoints.glob("clinc150-tracer-no-gbt-order-seeded-default/*.json")
        for row in json.loads(p.read_text()).get("rows", [])
        if row["scenario"] == "iid"
    ]
    lines = [
        "# CLINC150: in-scope versus out-of-scope errors",
        "",
        "**Dev only, label-as-teacher; API $0.** No new fits were run for this report.",
        "",
        "Stepdown: original current-main request logs. TRACER: the review's "
        "refit of the default order-seeded no-GBT profile "
        "(0.3.3). Refit hardware/thread metadata was not recorded. "
        "Original study machine/provider are retained in JSON; the refit "
        "is separate evidence, never pooled into the original study.",
        "",
        "Five of six refit accepted/error totals match the original "
        "checkpoint. At 1%, seed 2 the refit accepts 3,626 versus the "
        "original 3,627; both have 72 errors. Its scope split is "
        "approximate evidence for the original run. Matching totals "
        "elsewhere do not prove identical predictions. Tuned-profile scope "
        "splits are unavailable; no refit was run tonight.",
        "",
        "Error is wrong answers / accepted inputs within each scope; "
        "coverage uses all inputs in that scope (4,500 in-scope; 1,000 "
        "OOS). These are finite-test diagnostics, not population guarantees.",
        "",
        "| Target error | Seed | Method / source | In-scope accepted / "
        "total | In-scope wrong / accepted (error) | OOS accepted / total "
        "| OOS wrong / accepted (error) |",
        "|---|---:|---|---|---|---|---|",
    ]
    records = []
    for refit in evidence["rows"]:
        epsilon = round(1 - refit["target"], 2)
        row = next(
            x
            for x in original
            if x["seed"] == refit["seed"] and round(float(x["epsilon"]), 2) == epsilon
        )
        raw = raw_records(root, row)
        if raw is None:
            raise ValueError("Missing original Stepdown scope logs")
        tracer = {}
        for scope, field in (("in_scope", "inscope"), ("out_of_scope", "oos")):
            errors, accepted, total = map(int, re.findall(r"\d+", refit[field]))
            tracer[scope] = dict(
                errors=errors,
                accepted=accepted,
                total=total,
                coverage=accepted / total,
                accepted_error=errors / accepted,
            )
        sd = split_records(raw)
        matches = (
            row["n_cheap"] == refit["acc"]
            and round(row["cheap_disagreement"] * row["n_cheap"]) == refit["err"]
        )
        records.append(
            dict(
                seed=row["seed"],
                epsilon=epsilon,
                tracer_refit=tracer,
                stepdown_original=sd,
                refit_totals_match_original=matches,
                original_tracer_accepted=row["n_cheap"],
                refit_tracer_accepted=refit["acc"],
                original_study_hardware={
                    k: row[k] for k in ("machine", "cpu", "gpu", "onnxruntime_provider")
                },
            )
        )
        for name, counts in (
            ("Stepdown / original logs", sd),
            ("TRACER / reviewer refit" + (" *" if not matches else ""), tracer),
        ):
            a, b = counts["in_scope"], counts["out_of_scope"]
            lines.append(
                f"| {epsilon:.0%} | {row['seed']} | {name} | "
                f"{a['accepted']}/{a['total']} | {a['errors']}/{a['accepted']} "
                f"({a['accepted_error']:.2%}) | {b['accepted']}/{b['total']} | "
                f"{b['errors']}/{b['accepted']} ({b['accepted_error']:.2%}) |"
            )
    lines += [
        "",
        "TRACER's in-scope accepted error exceeds target in 2/3 refits at "
        "1%, and 3/3 at 3%; OOS errors explain much, but not all, of its "
        "aggregate error. Stepdown accepts only three OOS inputs per seed, "
        "all wrong. Its coverage is **40.2% of all rows, about 49% of "
        "in-scope rows**, at both targets.",
    ]
    (out / "scope-breakdown.md").write_text("\n".join(lines) + "\n")
    (out / "scope-breakdown.json").write_text(
        json.dumps(
            dict(
                provenance=evidence["provenance"],
                source_review_commit=evidence["source_review_commit"],
                api_cost_usd=0,
                per_seed=records,
            ),
            indent=2,
        )
        + "\n"
    )
