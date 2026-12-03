"""Held-out diagnostics; does not infer population risk from a finite test rate."""

from collections import defaultdict

import numpy as np
from scipy.stats import beta


def upper_bound(errors, count, delta=0.05):
    if count == 0:
        return None
    if errors == count:
        return 1.0
    return float(beta.ppf(1 - delta, errors + 1, count - errors))


def interval(errors, count, delta=0.05):
    if not count:
        return None, None
    return (
        0.0 if errors == 0 else float(beta.ppf(delta / 2, errors, count - errors + 1)),
        1.0 if errors == count else float(beta.ppf(1 - delta / 2, errors + 1, count - errors)),
    )


def measure(records, epsilon, delta, shadow_rate, teacher_cost, cheap_cost=0.0):
    n = len(records)
    cheap = [r for r in records if r["tier"] != "fallback"]
    disagreements = sum(r["answer"] != r["teacher"] for r in cheap)
    coverage = len(cheap) / n
    error = disagreements / len(cheap) if cheap else None
    teacher_error = sum(r["teacher"] != r["truth"] for r in records) / n
    error_truth = sum(r["answer"] != r["truth"] for r in records) / n
    costs = n * (1 - coverage + coverage * shadow_rate) * teacher_cost + len(cheap) * cheap_cost
    result = {
        "n_test": n,
        "n_cheap": len(cheap),
        "coverage": coverage,
        "cheap_disagreement": error,
        "cheap_disagreement_ucb": upper_bound(disagreements, len(cheap), delta),
        "observed_test_exceedance": None if error is None else int(error > epsilon),
        "teacher_error": teacher_error,
        "error_truth": error_truth,
        "added_error_truth": error_truth - teacher_error,
        "modeled_cost_usd": costs,
        "expected_shadow_calls": len(cheap) * shadow_rate,
        "teacher_calls_per_request": 1 - coverage + coverage * shadow_rate,
        "teacher_calls_avoided_fraction": coverage * (1 - shadow_rate),
        "modeled_savings": 1 - costs / (n * teacher_cost) if teacher_cost else None,
    }
    by_tier = defaultdict(list)
    for row in records:
        by_tier[row["tier"]].append(row["latency_ms"])
    for tier, times in sorted(by_tier.items()):
        result[f"latency_{tier}_p50_ms"] = float(np.percentile(times, 50))
        result[f"latency_{tier}_p95_ms"] = float(np.percentile(times, 95))
    return result
