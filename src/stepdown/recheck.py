"""Test an existing artifact against new LLM answers, after a prompt or model change."""

from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Literal

from .calibrate import clopper_pearson_lower, clopper_pearson_upper
from .runtime import CompiledStep
from .step import Pairs


@dataclass(frozen=True)
class Recheck:
    """Whether an artifact still agrees with the LLM, returned by `recheck(compiled, pairs)`."""

    verdict: Literal["holds", "broken", "unclear"]
    requests: int
    local: int
    disagreements: int
    disagreement: float | None
    lower_bound: float
    upper_bound: float
    target_error: float
    confidence: float
    more_local: int | None
    changes: list[tuple[str, str, int]]

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-serializable values, e.g. `result.to_dict()`."""
        return asdict(self)

    def to_text(self) -> str:
        """Return the verdict, the counts and the next step as plain text."""
        budget, sure = f"{self.target_error:.2%} budget", f"{self.confidence:.0%} confidence"
        if self.verdict == "holds":
            first = (
                f"Holds: at most {self.upper_bound:.2%} of local answers differ, at {sure}. "
                "You can keep this artifact."
            )
        elif self.verdict == "broken":
            first = (
                f"Broken: at least {self.lower_bound:.2%} of local answers differ, at {sure}. "
                "Log answers from the new prompt or model and compile again."
            )
        elif self.more_local is not None:
            share = self.local / self.requests if self.local else 0.0
            extra = f" (about {self.more_local / share:,.0f} requests)" if share else ""
            first = (
                "Unclear: the rate so far is within budget, but there are too few answers. "
                f"At this rate it takes about {self.more_local:,} more local answers{extra}."
            )
        else:
            first = (
                "Unclear: the rate so far is over budget, but there are too few answers to be "
                "sure. Treat the artifact as broken unless a larger, fresh sample says otherwise."
            )
        rate = "" if self.disagreement is None else f" ({self.disagreement:.2%})"
        lines = [
            first,
            f"{self.local:,} of {self.requests:,} requests were answered locally. "
            f"{self.disagreements:,} of those answers{rate} differ from the LLM, against a "
            f"{budget}.",
        ]
        if self.changes:
            lines.append("Most common differences (local answer -> LLM answer):")
            lines += [f"  {local} -> {new}: {count:,}" for local, new, count in self.changes]
        return "\n".join(lines)


def _more_needed(errors: int, n: int, epsilon: float, delta: float) -> int | None:
    """Extra answers after which the same error rate would pass, or None if it never would."""
    rate = errors / n if n else 0.0
    if rate >= epsilon:
        return None

    def passes(size: int) -> bool:
        return clopper_pearson_upper(round(rate * size), size, delta) <= epsilon

    high = max(2 * n, 64)
    while not passes(high):
        high *= 2
        if high > 2**27:
            return None
    low = max(n, 1)
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (low, middle) if passes(middle) else (middle, high)
    return high - n


def recheck(
    compiled: CompiledStep,
    pairs: Pairs,
    target_error: float | None = None,
    confidence: float | None = None,
) -> Recheck:
    """Test whether local answers still match the LLM within budget.

    Pass recent requests with answers from the new prompt or model. They must be a
    random sample of traffic, and must not have been used to compile the artifact.
    Requests the artifact sends to the LLM do not count. The artifact is fixed, so a
    single exact binomial test applies: "holds" is wrong with probability at most
    `1 - confidence`. That is no longer true if you add answers and test again until
    it passes. The budget and confidence default to those of the compile.

    Example:
        `recheck(compiled, new_pairs).verdict` is "holds", "broken" or "unclear".
    """
    epsilon = compiled.report.target_error if target_error is None else target_error
    level = compiled.report.confidence if confidence is None else confidence
    if not 0 < epsilon < 1 or not 0 < level < 1:
        raise ValueError("The target error and confidence must be between 0 and 1.")
    requests = local = errors = 0
    changes: Counter[tuple[str, str]] = Counter()
    for text, expected in pairs:
        requests += 1
        result = compiled._route(text, replay=expected, observe=False)
        if result.tier == "fallback":
            continue
        local += 1
        answer = compiled._comparison_key(result.answer)
        expected = compiled._comparison_key(expected)
        if answer != expected:
            errors += 1
            changes[answer, expected] += 1
    if not requests:
        raise ValueError("There are no requests to check. Supply a log of new LLM answers.")
    delta = 1 - level
    upper = clopper_pearson_upper(errors, local, delta) if local else 1.0
    lower = clopper_pearson_lower(errors, local, delta) if local else 0.0
    verdict: Literal["holds", "broken", "unclear"] = (
        "holds" if upper <= epsilon else "broken" if lower > epsilon else "unclear"
    )
    return Recheck(
        verdict,
        requests,
        local,
        errors,
        errors / local if local else None,
        lower,
        upper,
        epsilon,
        level,
        _more_needed(errors, local, epsilon, delta) if verdict == "unclear" else None,
        [(old, new, count) for (old, new), count in changes.most_common(5)],
    )
