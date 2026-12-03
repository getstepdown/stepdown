"""Evaluate coverage, errors, cost and latency on held-out requests."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any

import numpy as np

from .runtime import CompiledStep
from .step import Pairs


@dataclass(frozen=True)
class EvalTierStats:
    """Counts, disagreement, and route latency for a single evaluation tier."""

    count: int
    coverage: float
    disagreements: int
    disagreement: float | None
    p50_latency_ms: float
    p95_latency_ms: float


@dataclass(frozen=True)
class EvalResult:
    """Held-out measurements, returned by `evaluate(compiled, pairs, 0.002)`."""

    count: int
    coverage: float
    cheap_path_disagreement: float | None
    added_error: float
    per_tier: dict[str, EvalTierStats]
    baseline_cost: float
    estimated_cost: float
    cost_savings: float
    savings_fraction: float
    p50_latency_ms: float
    p95_latency_ms: float
    teacher_error: float | None
    compiled_error: float | None
    added_error_vs_ground_truth: float | None

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-serializable metrics, e.g. `metrics.to_dict()`."""
        return asdict(self)


def _latencies(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    p50, p95 = np.percentile(values, [50, 95])
    return float(p50), float(p95)


def evaluate(
    compiled: CompiledStep,
    pairs: Pairs,
    cost_teacher: float,
    cost_cheap: float = 0.0,
    ground_truth: Iterable[str] | None = None,
) -> EvalResult:
    """Evaluate labeled pairs and estimate savings including expected shadow calls.

    Ground truth, if supplied, is a sequence of labels aligned with the pairs.
    If the artifact has no teacher, replay the provided teacher labels on
    fallback. Evaluation leaves shadow sampling and production logs untouched.

    Example:
        `metrics = evaluate(compiled, [("refund", "billing")], cost_teacher=0.002)`
    """
    if any(not isfinite(cost) or cost < 0 for cost in (cost_teacher, cost_cheap)):
        raise ValueError("Costs must be finite and nonnegative.")
    rows = list(pairs)
    truth = list(ground_truth) if ground_truth is not None else None
    n = len(rows)
    if truth is not None and len(truth) != n:
        raise ValueError("Ground truth must contain one label per input pair.")

    tier_latencies: dict[str, list[float]] = defaultdict(list)
    disagreements: dict[str, int] = defaultdict(int)
    latency = []
    teacher_errors = compiled_errors = 0
    for index, (text, expected) in enumerate(rows):
        result = compiled._route(text, replay=expected, observe=False)
        answer = compiled._comparison_key(result.answer)
        expected = compiled._comparison_key(expected)
        tier_latencies[result.tier].append(result.latency_ms)
        latency.append(result.latency_ms)
        disagreements[result.tier] += answer != expected
        if truth is not None:
            actual = compiled._comparison_key(truth[index])
            teacher_errors += expected != actual
            compiled_errors += answer != actual
    per_tier = {}
    for tier in ("code", "model", "fallback"):
        values = tier_latencies[tier]
        count = len(values)
        errors = disagreements[tier]
        per_tier[tier] = EvalTierStats(
            count,
            count / n if n else 0.0,
            errors,
            errors / count if count else None,
            *_latencies(values),
        )
    cheap = n - per_tier["fallback"].count
    errors = disagreements["code"] + disagreements["model"]
    baseline = n * cost_teacher
    shadow_rate = (
        compiled.monitor.rate
        if compiled.monitor is not None
        else (compiled.report.shadow_rate if compiled.fallback is None else 0.0)
    )
    cost = (n - cheap + cheap * shadow_rate) * cost_teacher + cheap * cost_cheap
    savings = baseline - cost
    teacher_error = teacher_errors / n if truth is not None and n else None
    compiled_error = compiled_errors / n if truth is not None and n else None
    return EvalResult(
        n,
        cheap / n if n else 0.0,
        errors / cheap if cheap else None,
        errors / n if n else 0.0,
        per_tier,
        baseline,
        cost,
        savings,
        savings / baseline if baseline else 0.0,
        *_latencies(latency),
        teacher_error,
        compiled_error,
        (compiled_errors - teacher_errors) / n if truth is not None and n else None,
    )
