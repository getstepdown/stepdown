"""Exact one-sided binomial tests and Learn-then-Test fixed-sequence selection."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil, expm1, inf, log, log1p, nextafter

from scipy.stats import beta, binom

from .config import EMBEDDING
from .gate import ScoredPrediction, Thresholds


def clopper_pearson_upper(errors: int, n: int, delta: float) -> float:
    """Return the one-sided binomial upper limit at confidence 1 - delta.

    Example:
        >>> round(clopper_pearson_upper(0, 300, 0.05), 4)
        0.0099
    """
    if not 0 <= errors <= n or not 0 < delta < 1:
        raise ValueError("Require 0 <= errors <= n and 0 < delta < 1.")
    if errors == n:
        return 1.0
    if errors == 0:
        return -expm1(log(delta) / n)
    return float(beta.isf(delta, errors + 1, n - errors))


def clopper_pearson_lower(errors: int, n: int, delta: float) -> float:
    """Return the one-sided binomial lower limit at confidence 1 - delta.

    Example:
        `clopper_pearson_lower(10, 100, 0.05)` estimates a floor on disagreement.
    """
    if not 0 <= errors <= n or not 0 < delta < 1:
        raise ValueError("Require 0 <= errors <= n and 0 < delta < 1.")
    return float(beta.ppf(delta, errors, n - errors + 1)) if errors else 0.0


def minimum_zero_error_count(epsilon: float, delta: float) -> int:
    """Return the smallest sample able to pass with zero errors.

    Example:
        >>> minimum_zero_error_count(0.01, 0.05)
        299
    """
    if not 0 < epsilon < 1 or not 0 < delta < 1:
        raise ValueError("epsilon and delta must be between zero and one.")
    n = ceil(log(delta) / log1p(-epsilon))
    while n > 1 and clopper_pearson_upper(0, n - 1, delta) <= epsilon:
        n -= 1
    while clopper_pearson_upper(0, n, delta) > epsilon:
        n += 1
    return n


@dataclass(frozen=True)
class Trial:
    """Accepted count, disagreements, and raw test limit for one fixed policy."""

    accepted: int
    errors: int
    upper: float

    @classmethod
    def from_answers(
        cls,
        answers: Sequence[tuple[str | None, str]],
        delta: float,
    ) -> "Trial":
        """Count agreements among proposed answers, with None representing abstention."""
        accepted = sum(answer is not None for answer, _ in answers)
        errors = sum(answer is not None and answer != teacher for answer, teacher in answers)
        return cls(accepted, errors, clopper_pearson_upper(errors, accepted, delta))


@dataclass(frozen=True)
class Selection:
    """The last passing configuration and the first failed test, if any."""

    thresholds: Thresholds | None
    passing: Trial | None
    failed: Trial | None


# Each subsequent configuration weakens both thresholds. The sequence and its
# start must be fixed independently of the observations used in the tests.
_CANDIDATES = tuple(
    Thresholds(confidence, novelty)
    for confidence, novelty in (
        (0.995, 0.15),
        (0.985, 0.10),
        (0.97, 0.05),
        (0.95, 0.05),
        (0.925, 0.05),
        (0.90, 0.05),
        (0.85, 0.05),
        (0.80, 0.05),
        (0.75, 0.05),
        (0.70, 0.05),
        (0.65, 0.05),
        (0.60, 0.05),
        (0.55, 0.05),
        (0.50, 0.05),
        (0.45, 0.05),
        (0.40, 0.05),
        (0.35, 0.05),
        (0.30, 0.05),
        (0.25, 0.05),
        (0.20, 0.05),
        (0.15, 0.05),
        (0.10, 0.05),
        (0.05, 0.05),
        (0.0, 0.05),
    )
)


# The semantic gate keeps its class-neighbor evidence floor even when
# confidence is relaxed. Finer high-confidence thresholds let the
# certification sample distinguish low-error semantic policies.
_EMBED_CANDIDATES = tuple(
    Thresholds(confidence, EMBEDDING.novelty_floor)
    for confidence in sorted(
        {candidate.confidence for candidate in _CANDIDATES} | set(EMBEDDING.high_confidences),
        reverse=True,
    )
)


def semantic_candidates(
    folds: Sequence[Sequence[ScoredPrediction]], *, normalize_by_class: bool = False
) -> tuple[Thresholds, ...]:
    """Choose a shared novelty family against unknown classes simulated in training."""
    if not folds:
        # Sparse logs cannot estimate class-holdout rates. Keep the fixed
        # fallback verified on small Banking77 exports.
        return tuple(
            Thresholds(
                candidate.confidence,
                EMBEDDING.broad_novelty_floor
                if candidate.confidence < EMBEDDING.sparse_confidence_credit_min
                else EMBEDDING.novelty_floor,
            )
            for candidate in _EMBED_CANDIDATES
        )

    credit = EMBEDDING.confidence_credit_min
    high, low = [], []
    for fold in folds:
        high_values: list[float] = []
        low_values: list[float] = []
        for score in fold:
            if score.covered and score.supported:
                (high_values if score.confidence >= credit else low_values).append(score.novelty_p)
        high.append(high_values)
        low.append(low_values)
    sizes = [len(fold) for fold in folds]

    def cutoff(values: Sequence[float], allowance: int) -> float:
        if allowance < 0:
            return inf
        if len(values) <= allowance:
            return EMBEDDING.novelty_floor
        # The gate accepts equality. Step just above the first excluded rank
        # so tied scores cannot exceed the allowance.
        return max(EMBEDDING.novelty_floor, nextafter(sorted(values, reverse=True)[allowance], inf))

    def guarded_floor(
        values: list[list[float]], margin: float, already_accepted: list[int]
    ) -> float:
        pooled_limit = int((EMBEDDING.unknown_rate - margin) * sum(sizes)) - sum(already_accepted)
        fold_rate = EMBEDDING.worst_fold_unknown_rate - margin
        return max(
            cutoff([p for group in values for p in group], pooled_limit),
            *(
                cutoff(group, int(fold_rate * size) - accepted)
                for group, size, accepted in zip(values, sizes, already_accepted, strict=True)
            ),
        )

    no_credit = [0] * len(folds)
    high_margin = EMBEDDING.high_confidence_unknown_margin
    credit_floor = (
        EMBEDDING.normalized_credit_novelty_floor
        if normalize_by_class
        else EMBEDDING.credit_novelty_floor
    )
    high_floor = max(credit_floor, guarded_floor(high, high_margin, no_credit))
    if high_floor > 1:
        return ()
    high_counts = [sum(p >= high_floor for p in group) for group in high]
    # Apply the stricter margin to the entire lower-confidence band. The
    # combined policy also has to pass the overall class-holdout guard.
    combined_margin = (
        EMBEDDING.normalized_combined_unknown_margin if normalize_by_class else high_margin
    )
    broad_floor = max(
        high_floor,
        guarded_floor(low, EMBEDDING.broad_unknown_margin, no_credit),
        guarded_floor(low, combined_margin, high_counts),
    )
    return tuple(
        Thresholds(candidate.confidence, high_floor)
        if candidate.confidence >= credit
        else Thresholds(candidate.confidence, broad_floor, credit, high_floor)
        for candidate in _EMBED_CANDIDATES
        if not normalize_by_class or candidate.confidence >= EMBEDDING.normalized_min_confidence
        if candidate.confidence >= credit or broad_floor <= 1
    )


def projected_power(
    accepted: int,
    errors: int,
    training_size: int,
    certification_size: int,
    epsilon: float,
    delta: float,
) -> float:
    """Estimate a fixed configuration's test power from held-out training scores."""
    n = accepted * certification_size // training_size if training_size else 0
    if not n:
        return 0.0
    # Largest error count whose exact binomial test would pass.
    quantile = int(binom.ppf(delta, n, epsilon))
    allowed = quantile if binom.cdf(quantile, n, epsilon) <= delta else quantile - 1
    error_rate = (errors + 0.5) / (accepted + 1)
    return float(binom.cdf(allowed, n, error_rate))


def candidate_sequence(
    train: Sequence[tuple[ScoredPrediction | None, str]],
    calibration_size: int,
    epsilon: float,
    delta: float,
    *,
    semantic: bool = False,
    max_power_start: bool = False,
    learned_candidates: tuple[Thresholds, ...] | None = None,
    anchor_epsilon: float | None = None,
    prefer_expected_coverage: bool = False,
) -> tuple[Thresholds, ...]:
    """Plan a fixed starting point from out-of-fold acceptance and error estimates.

    Project the accepted count onto the certification sample size and allow
    for sampling variation in the projected error count. Certification uses
    the resulting sequence and a separate sample.

    When requested, balance coverage against first-test power. Failure at the
    start certifies nothing, so weigh projected coverage by squared power.
    Each fixed sequence spends the full supplied level. Multiple sequences
    would need levels fixed in advance whose sum is at most that level
    (Bonferroni). Dividing the level can leave fewer useful starts.
    """
    required = minimum_zero_error_count(epsilon, delta)
    if not train or calibration_size < required:
        return ()
    candidates = (
        learned_candidates
        if learned_candidates is not None
        else _EMBED_CANDIDATES
        if semantic
        else _CANDIDATES
    )
    if not candidates:
        return ()
    # Keep the tighter budget's start on the same training and split plan.
    # Looser tests can then pass its entire prefix before testing wider routes.
    anchor_error = epsilon if anchor_epsilon is None else anchor_epsilon
    anchor_required = (
        minimum_zero_error_count(anchor_error, delta)
        if max_power_start and epsilon > anchor_error
        else calibration_size + 1
    )
    planned = []
    for index, thresholds in enumerate(candidates):
        errors = accepted = 0
        for prediction, teacher in train:
            if prediction is not None and prediction.rejection(thresholds) is None:
                accepted += 1
                errors += prediction.label != teacher
        projected_count = accepted * calibration_size // len(train)
        # Even zero disagreements cannot certify below this projected count.
        if projected_count < required:
            continue
        power = projected_power(accepted, errors, len(train), calibration_size, epsilon, delta)
        if not semantic and not max_power_start and power >= 0.8:
            return candidates[index:]
        anchor_power = (
            projected_power(accepted, errors, len(train), calibration_size, anchor_error, delta)
            if projected_count >= anchor_required
            else 0.0
        )
        planned.append((accepted, thresholds, power, anchor_power))
    if not semantic and not max_power_start:
        return ()
    if not planned:
        return ()
    if learned_candidates is not None:
        # Learned threshold pairs trade confidence for novelty. Fixed-sequence
        # testing does not require nesting. Order by train-only estimated
        # coverage so the tested sequence still progresses toward wider policies.
        planned.sort(key=lambda item: item[0])
    powers = [item[2] for item in planned]

    def start_score(index: int, power: float) -> float:
        return planned[index][0] * power**2 if prefer_expected_coverage else power

    # Reuse the lower budget's start whenever its training plan is viable.
    best = max(range(len(powers)), key=lambda index: start_score(index, powers[index]))
    if powers[best] == 0:
        return ()
    if max_power_start:
        anchor = max(range(len(planned)), key=lambda index: start_score(index, planned[index][3]))
        if planned[anchor][3] > 0:
            best = anchor
    start = (
        best
        if max_power_start
        else next((index for index, power in enumerate(powers) if power >= 0.8), best)
    )
    stop = next(
        (index for index in range(start + 1, len(powers)) if powers[index] < 0.2),
        len(powers),
    )
    sequence = planned[start:stop]
    if not prefer_expected_coverage and sequence[0][1].credit_novelty_p is None:
        # Once a credible test can enter the broader confidence band, keep
        # the chosen high-confidence start and then test widening two-band
        # routes. Use the anchor's power to choose the same transition at
        # both budgets.
        anchored = planned[best][3] > 0
        broad = next(
            (
                index
                for index, (_, policy, _, _) in enumerate(sequence)
                if policy.credit_novelty_p is not None
            ),
            None,
        )
        if broad is not None and all(
            (anchor_power if anchored else power) >= 0.2
            for _, _, power, anchor_power in sequence[1 : broad + 1]
        ):
            sequence = [sequence[0], *sequence[broad:]]
    return tuple(item[1] for item in sequence)


def fixed_sequence(
    sequence: Sequence[Thresholds],
    calibration: Sequence[tuple[ScoredPrediction | None, str]],
    epsilon: float,
    delta: float,
    *,
    prefer_coverage: bool = False,
) -> Selection:
    """Stop at the first failed test, returning the last passing configuration.

    Example:
        `result = fixed_sequence(train_order, scored_calibration, 0.01, 0.05)`
    """
    selected = Selection(None, None, None)
    for thresholds in sequence:
        trial = Trial.from_answers(
            [
                (
                    prediction.label
                    if prediction is not None and prediction.rejection(thresholds) is None
                    else None,
                    teacher,
                )
                for prediction, teacher in calibration
            ],
            delta,
        )
        if trial.upper > epsilon:
            return Selection(selected.thresholds, selected.passing, trial)
        if (
            not prefer_coverage
            or selected.passing is None
            or trial.accepted >= selected.passing.accepted
        ):
            selected = Selection(thresholds, trial, None)
    return selected
