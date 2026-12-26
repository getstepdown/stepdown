"""Build, calibrate, and report a local classification cascade."""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from math import ceil
from pathlib import Path
from random import Random
from typing import Any

import numpy as np

from .calibrate import (
    _CANDIDATES,
    Trial,
    candidate_sequence,
    clopper_pearson_upper,
    fixed_sequence,
    minimum_zero_error_count,
    projected_power,
    semantic_candidates,
)
from .config import EMBEDDING
from .diagnosis import balance_warning
from .errors import NotEnoughData
from .gate import (
    NoveltyGate,
    ScoredPrediction,
    Thresholds,
    require_rule_familiarity,
    score_prediction,
)
from .monitor import LogEvent, ShadowMonitor
from .probabilities import read, strip
from .report import CompileReport, TierStats
from .runtime import CompiledStep
from .split import group_records, split_records
from .step import AsyncTeacher, Teacher, split_teacher
from .store import Record
from .structured import FIELD_PROPOSAL_BACKEND, OutputSchema, compile_structured
from .tiers.embedding import LocalEncoder
from .tiers.exact import learn_exact
from .tiers.model import LocalModel, ModelPrediction
from .tiers.rules import CodeTier, learn_rules


@dataclass
class _TrainingPlans:
    """Training-only scores reused by an audit over the same ordered inputs."""

    classes: dict[tuple[object, ...], list[list[ScoredPrediction]]] = field(default_factory=dict)
    requests: dict[tuple[object, ...], list[tuple[ScoredPrediction | None, str]]] = field(
        default_factory=dict
    )


def _data_hash(records: Sequence[Record]) -> str:
    digest = hashlib.sha256()
    for row in records:
        digest.update(
            json.dumps([row.input, row.output], ensure_ascii=True).encode("ascii") + b"\n"
        )
        probabilities = read(row)
        if probabilities is not None:
            digest.update(json.dumps(probabilities, sort_keys=True).encode("ascii") + b"\n")
    return digest.hexdigest()


def _score(
    predictions: Sequence[ModelPrediction],
    distances: Any,
    reference_scores: Any,
) -> list[ScoredPrediction]:
    return [
        score_prediction(prediction, float(distance), reference_scores)
        for prediction, distance in zip(predictions, distances, strict=True)
    ]


def _training_folds(train: Sequence[Record]) -> Iterator[tuple[list[Record], Sequence[Record]]]:
    fold_count = min(5, len(train))
    if fold_count < 2:
        return
    for fold in range(fold_count):
        # The outer split has already shuffled the request positions.
        fit = [row for index, row in enumerate(train) if index % fold_count != fold]
        yield fit, train[fold::fold_count]


def _code_has_power(
    train: Sequence[Record],
    build_code: Callable[[Sequence[Record]], CodeTier],
    certification_size: int,
    epsilon: float,
    delta: float,
) -> bool:
    accepted = errors = 0
    for fit, validation in _training_folds(train):
        code = build_code(fit)
        for row in validation:
            candidate = code.predict(row.normalized_input)
            if candidate is not None:
                accepted += 1
                errors += candidate[0] != row.output
    return projected_power(accepted, errors, len(train), certification_size, epsilon, delta) >= 0.5


def _out_of_fold_scores(
    train: Sequence[Record],
    seed: int,
    k: int,
    k_min: int,
    char_ngrams: bool,
    build_code: Callable[[Sequence[Record]], CodeTier] | None,
    encoder: LocalEncoder | None = None,
    reference: list[float] | None = None,
    *,
    normalize_by_class: bool = False,
    rule_thresholds: Thresholds | None = None,
) -> list[tuple[ScoredPrediction | None, str]]:
    """Estimate the cascade on training requests held out of each fitted fold."""
    result: list[tuple[ScoredPrediction | None, str]] = []
    for fit, validation in _training_folds(train):
        model = LocalModel.fit(fit, seed, k_min, char_ngrams, encoder)
        if model is None:
            result.extend((None, row.output) for row in validation)
            continue
        gate = NoveltyGate.fit(model, fit, k, normalize_by_class=normalize_by_class)
        predictions, distances = gate.signals(model, [row.normalized_input for row in validation])
        if reference is not None:
            reference.extend(float(distance) for distance in distances)
        # Use within-fold ranks for planning. Deployment scores are ranked
        # against a separate held-out novelty sample.
        scores = _score(predictions, distances, np.sort(distances))
        code = build_code(fit) if build_code is not None else None
        gate.calibration = np.sort(distances)
        texts = [row.normalized_input for row in validation]
        answers = (
            gate.filter_rules(model, code, texts, rule_thresholds)
            if code is not None and rule_thresholds is not None
            else [code.predict(text) if code is not None else None for text in texts]
        )
        for row, score, answer in zip(validation, scores, answers, strict=True):
            if code is not None:
                score = require_rule_familiarity(score, code, row.normalized_input, rule_thresholds)
            result.append((None if answer is not None else score, row.output))
    return result


def _has_class_holdout_support(train: Sequence[Record]) -> bool:
    n_labels = len({row.output for row in train})
    return (
        n_labels >= EMBEDDING.class_folds
        and len(train) >= EMBEDDING.class_holdout_rows_per_label * n_labels
    )


def _class_holdout_scores(
    train: Sequence[Record],
    seed: int,
    k: int,
    k_min: int,
    char_ngrams: bool,
    encoder: LocalEncoder,
    *,
    normalize_by_class: bool = False,
) -> list[list[ScoredPrediction]]:
    if not _has_class_holdout_support(train):
        return []
    labels = sorted({row.output for row in train})
    Random(seed).shuffle(labels)
    scores = []
    for fold in range(EMBEDDING.class_folds):
        held_labels = set(labels[fold :: EMBEDDING.class_folds])
        fit, reference = split_records(
            [row for row in train if row.output not in held_labels],
            EMBEDDING.known_reference_fraction,
            seed + fold,
        )
        model = LocalModel.fit(fit, seed, k_min, char_ngrams, encoder)
        if model is None:
            continue
        gate = NoveltyGate.fit(model, fit, k, normalize_by_class=normalize_by_class)
        if normalize_by_class:
            ranks = gate.training_reference
        else:
            _, distances = gate.signals(model, [row.normalized_input for row in reference])
            ranks = np.sort(distances)
        held_texts = [row.normalized_input for row in train if row.output in held_labels]
        predictions, distances = gate.signals(model, held_texts)
        scores.append(_score(predictions, distances, ranks))
    return scores


def _fit_field_proposal(
    name: str,
    train: list[Record],
    epsilon: float,
    holdout_size: int,
    *,
    confidence: float,
    seed: int,
    k: int,
    k_min: int,
    char_ngrams: bool,
    encoder: LocalEncoder | None,
    build_code: Callable[[Sequence[Record]], CodeTier],
    exact_only: bool,
) -> CompiledStep:
    """Fit a fixed proposal using every outer training row and training-only folds."""
    delta = 1 - confidence
    code = build_code(train)
    code_enabled = bool(code.exact or code.rules) and _code_has_power(
        train,
        build_code,
        holdout_size,
        epsilon,
        delta,
    )
    model = (
        None
        if exact_only and code_enabled
        else LocalModel.fit(
            train,
            seed,
            k_min,
            char_ngrams,
            encoder,
        )
    )
    thresholds = None
    novelty = None
    rule_thresholds = None
    if model is not None:
        reference: list[float] = []
        planned = _out_of_fold_scores(
            train,
            seed,
            k,
            k_min,
            char_ngrams,
            build_code if code_enabled and not code.rules else None,
            encoder,
            reference,
        )
        class_folds = (
            _class_holdout_scores(train, seed, k, k_min, char_ngrams, encoder) if encoder else []
        )
        novelty = NoveltyGate.fit(model, train, k)
        novelty.calibration = np.sort(np.asarray(reference, dtype=np.float64))
        if code_enabled and code.rules:
            family = semantic_candidates(class_folds) if encoder is not None else _CANDIDATES
            rule_thresholds = (
                Thresholds(family[-1].confidence, family[-1].novelty_p)
                if family
                else Thresholds(0, 2.0)
            )
        if rule_thresholds is not None:
            planned = _out_of_fold_scores(
                train,
                seed,
                k,
                k_min,
                char_ngrams,
                build_code,
                encoder,
                rule_thresholds=rule_thresholds,
            )
        sequence = candidate_sequence(
            planned,
            holdout_size,
            epsilon,
            delta,
            semantic=encoder is not None,
            max_power_start=True,
            learned_candidates=semantic_candidates(class_folds) if encoder is not None else None,
        )
        if sequence:
            thresholds = sequence[0]
    report = CompileReport(
        name,
        epsilon,
        confidence,
        0,
        seed,
        len(train),
        len({row.normalized_input for row in train}),
        len(train),
        0,
        0,
        0,
        code_enabled,
        len(code.exact),
        len(code.rules),
        thresholds.to_dict() if thresholds is not None else None,
        dict(sorted(Counter(row.output for row in train).items())),
        k_min,
        0,
        {tier: TierStats(0, None, 0, None) for tier in ("code", "model", "cheap", "fallback")},
        ("Training-only field proposal. Only the parent structured policy is certified.",),
        model_backend=FIELD_PROPOSAL_BACKEND,
    )
    return CompiledStep(
        name,
        code,
        model if thresholds is not None or rule_thresholds is not None else None,
        novelty if thresholds is not None or rule_thresholds is not None else None,
        thresholds,
        report,
        _data_hash(train),
        rule_thresholds=rule_thresholds,
    )


def compile_step(
    name: str,
    records: Iterable[Record | tuple[str, str]],
    fallback: Teacher | AsyncTeacher | None = None,
    target_error: float = 0.01,
    confidence: float = 0.95,
    calib_fraction: float = 0.3,
    shadow_rate: float = 0.02,
    seed: int = 0,
    *,
    min_repeats: int = 1,
    min_support: int = 8,
    min_precision: float = 0.98,
    k_min: int = 5,
    k: int = 5,
    char_ngrams: bool = False,
    embedding_model: str | Path | None = None,
    encoding_cache: str | Path | None = None,
    log: LogEvent | None = None,
    small_data: str | None = None,
    output_schema: Mapping[str, Any] | None = None,
    certification: str = "joint",
    field_errors: Mapping[str, float] | None = None,
    async_fallback: AsyncTeacher | None = None,
    use_probabilities: bool = True,
    _prepared_encoder: LocalEncoder | None = None,
    _training_plans: _TrainingPlans | None = None,
) -> CompiledStep:
    """Fit on train logs and certify local routes on held-out examples.

    For short logs, `small_data="max_power"` starts at the training estimate
    with the highest certification power. For repetitive logs,
    `small_data="exact_first"` can select and test only the exact table.

    If rows carry label probabilities, the local model trains toward them unless
    `use_probabilities=False`. Certification always uses the logged answers.

    Example:
        `compiled = compile_step("tickets", store, fallback=teacher, seed=3)`
    """
    if (
        not name.strip()
        or not 0 < target_error < 1
        or not 0 < confidence < 1
        or not 0 <= shadow_rate <= 1
        or k < 1
        or k_min < 1
    ):
        raise ValueError(
            "Provide a name, valid error and confidence levels, and positive k values."
        )
    if small_data not in (None, "max_power", "exact_first"):
        raise ValueError("Use small_data='exact_first', 'max_power', or leave it unset.")
    fallback, async_fallback = split_teacher(fallback, async_fallback)
    rows = [row if isinstance(row, Record) else Record(*row) for row in records]
    if not use_probabilities:
        rows = strip(rows)
    missing_labels = 0
    if output_schema is None and (certification != "joint" or field_errors is not None):
        raise ValueError("Structured certification options require output_schema.")
    if output_schema is not None:
        schema = OutputSchema.parse(output_schema)
        if schema.kind == "string":
            allowed = set(schema.fields["value"])
            if any(row.output not in allowed for row in rows):
                raise ValueError("A teacher label is outside the declared string enum.")
            missing_labels = len(allowed - {row.output for row in rows})
            if certification != "joint" or field_errors is not None:
                raise ValueError("A string enum uses the ordinary single-label certificate.")
        else:
            path = embedding_model or os.getenv("STEPDOWN_EMBEDDING_MODEL")
            field_encoder = _prepared_encoder
            owns_encoder = field_encoder is None and bool(path)
            if field_encoder is None and path:
                field_encoder = (
                    LocalEncoder(path, cache=encoding_cache)
                    if encoding_cache
                    else LocalEncoder(path)
                )
                field_encoder.prepare([row.normalized_input for row in rows])

            def field_code(records: Sequence[Record]) -> CodeTier:
                rules = (
                    ()
                    if small_data == "exact_first"
                    else learn_rules(
                        records,
                        min_support,
                        min_precision,
                    )
                )
                return CodeTier(learn_exact(records, min_repeats), rules)

            def fit_field(
                field: str,
                train: list[Record],
                epsilon: float,
                holdout_size: int,
            ) -> CompiledStep:
                return _fit_field_proposal(
                    field,
                    train,
                    epsilon,
                    holdout_size,
                    confidence=confidence,
                    seed=seed,
                    k=k,
                    k_min=k_min,
                    char_ngrams=char_ngrams,
                    encoder=field_encoder,
                    build_code=field_code,
                    exact_only=small_data == "exact_first",
                )

            try:
                return compile_structured(
                    name,
                    rows,
                    schema,
                    fit_field,
                    fallback=fallback,
                    async_fallback=async_fallback,
                    epsilon=target_error,
                    confidence=confidence,
                    calib_fraction=calib_fraction,
                    seed=seed,
                    shadow_rate=shadow_rate,
                    certification=certification,
                    field_errors=field_errors,
                    log=log,
                    data_hash=_data_hash(rows),
                )
            finally:
                if owns_encoder and field_encoder is not None:
                    field_encoder.finish()
    if rows and len({row.output for row in rows}) == 1:
        raise NotEnoughData(
            f"All {len(rows):,} logged requests contain one distinct answer. "
            "Collect representative logs containing at least two distinct answers before compiling."
        )
    groups = group_records(rows)
    if len(rows) < 200:
        message = f"Got {len(rows)} requests. Log at least 200 rows before compiling."
        if 0 < calib_fraction < 1:
            minimum = minimum_zero_error_count(target_error, 1 - confidence)
            baseline = ceil(minimum / (0.75 * calib_fraction))
            message += (
                f" At this budget, plan for around {max(200, baseline):,} rows or more "
                f"to get {minimum:,} accepted certification requests with zero disagreements."
            )
        raise NotEnoughData(message)
    train, calibration = split_records(rows, calib_fraction, seed)
    delta = 1 - confidence

    def build_exact(records: Sequence[Record]) -> CodeTier:
        return CodeTier(learn_exact(records, min_repeats), ())

    # The training-only screen selects the whole policy family before any held-out
    # labels are read. Exact-only policies need neither a novelty sample nor
    # multiplicity correction, so one independent binomial test uses all of delta.
    exact_only = small_data == "exact_first" and _code_has_power(
        train, build_exact, len(calibration), target_error, delta
    )
    model_path = (
        embedding_model if embedding_model is not None else os.getenv("STEPDOWN_EMBEDDING_MODEL")
    )
    encoder = None if exact_only else _prepared_encoder
    if encoder is None and model_path and not exact_only:
        encoder = (
            LocalEncoder(model_path, cache=encoding_cache)
            if encoding_cache
            else LocalEncoder(model_path)
        )
    if encoder is not None and _prepared_encoder is None:
        encoder.prepare([row.normalized_input for row in rows])
    model = None if exact_only else LocalModel.fit(train, seed, k_min, char_ngrams, encoder)
    training_novelty = encoder is not None and _has_class_holdout_support(train)
    novelty_size = (
        max(1, len(calibration) // 4)
        if model is not None and len(calibration) > 1 and not training_novelty
        else 0
    )
    certification_rows = calibration[novelty_size:]
    n = len(certification_rows)

    def build_code(records: Sequence[Record]) -> CodeTier:
        return CodeTier(
            learn_exact(records, min_repeats), learn_rules(records, min_support, min_precision)
        )

    code = build_exact(train) if exact_only else build_code(train)
    has_code = bool(code.exact or code.rules)

    # Screen code on training folds before spending any certification
    # confidence budget on it in embedding mode.
    test_code = has_code and (
        encoder is None or _code_has_power(train, build_code, n, target_error, delta / 3)
    )
    # Reserve confidence for the code test and both possible model sequences.
    test_delta = delta / 3 if test_code and model is not None else delta
    need = minimum_zero_error_count(target_error, test_delta)
    class_folds: list[list[ScoredPrediction]] = []
    plan_key = (
        (id(encoder), seed, k, k_min, char_ngrams, *(id(row) for row in train))
        if _training_plans
        else ()
    )
    if encoder is not None and model is not None and n >= need:
        if _training_plans is not None and plan_key in _training_plans.classes:
            class_folds = _training_plans.classes[plan_key]
        else:
            class_folds = _class_holdout_scores(
                train, seed, k, k_min, char_ngrams, encoder, normalize_by_class=training_novelty
            )
            if _training_plans is not None:
                _training_plans.classes[plan_key] = class_folds
    # Fix the broadest training-selected model gate before reading certification
    # answers. A rule must agree with the model and pass that gate, including
    # its confidence cutoff. Rules always use the broad novelty floor, without
    # high-confidence credit. Novelty alone can admit ambiguous nearby classes.
    # The existing code test certifies this gated partition at the same delta.
    novelty = None
    rule_thresholds = None
    if model is not None and (novelty_size or training_novelty):
        novelty = NoveltyGate.fit(model, train, k, normalize_by_class=training_novelty)
        if training_novelty:
            novelty.calibration = novelty.training_reference
        else:
            _, reference_scores = novelty.signals(
                model, [row.normalized_input for row in calibration[:novelty_size]]
            )
            novelty.calibration = np.sort(reference_scores)
        if test_code and code.rules:
            family = (
                semantic_candidates(class_folds, normalize_by_class=training_novelty)
                if encoder is not None
                else _CANDIDATES
            )
            # An empty family means the training probes found no safe novelty
            # floor. A p-value cannot exceed one, so rules then always abstain.
            rule_thresholds = (
                Thresholds(family[-1].confidence, family[-1].novelty_p)
                if family
                else Thresholds(0, 2.0)
            )
    if novelty is None and code.rules:
        # A tiny reference split or an unusable feature vocabulary cannot
        # establish familiarity. Keep only exact matches in that case.
        code = CodeTier(code.exact, ())
    texts = [row.normalized_input for row in certification_rows]
    code_answers = (
        novelty.filter_rules(model, code, texts, rule_thresholds)
        if novelty is not None and model is not None and rule_thresholds is not None
        else [code.predict(text) if test_code else None for text in texts]
    )
    code_test = (
        Trial.from_answers(
            [
                (answer[0] if answer is not None else None, row.output)
                for row, answer in zip(certification_rows, code_answers, strict=True)
            ],
            test_delta,
        )
        if test_code
        else None
    )
    code_enabled = code_test is not None and code_test.upper <= target_error

    thresholds = None
    model_test = None
    sequence: Sequence[Thresholds] = ()
    scored: list[ScoredPrediction] = []
    model_epsilon = (
        min(target_error, EMBEDDING.planning_target_error)
        if code_enabled and rule_thresholds is not None and encoder is not None
        else target_error
    )
    warnings = []
    probability_rows = sum(read(row) is not None for row in train)
    if probability_rows:
        warnings.append(
            f"The local model trained toward logged label probabilities on {probability_rows:,} "
            f"of {len(train):,} training rows. Certification used the logged answers."
        )
    balance = balance_warning([row.output for row in rows])
    if balance is not None:
        warnings.append(balance)
    if missing_labels:
        warnings.append(f"{missing_labels} declared output labels have zero logged requests.")
    if code_enabled and rule_thresholds is not None:
        warnings.append(
            "Phrase rules require model agreement and training-selected familiarity "
            f"(confidence {rule_thresholds.confidence:g}, novelty p {rule_thresholds.novelty_p:g})."
        )
    if code_enabled and rule_thresholds is not None and encoder is not None:
        warnings.append(
            "Model expansion in a gated-rule cascade certifies at the smaller of the "
            f"requested budget and {EMBEDDING.planning_target_error:.0%}. "
            "Missing sibling categories can still pass the rule gate. Shadow observations "
            "disable affected output labels only after enough disagreements accumulate."
        )
    if training_novelty:
        warnings.append("Novelty ranks use leave-one-out distances from the training split.")
    if exact_only:
        warnings.append(
            "Training selected an exact-only policy. All held-out requests went to its one test."
        )
    if n < need:
        warnings.append(
            f"At least {need:,} accepted independent certification requests are "
            f"required even with zero disagreements. Only {n:,} were available."
        )
    if code_test is not None and not code_enabled:
        warnings.append(
            f"Code disabled. Its test accepted {code_test.accepted:,} requests "
            f"and returned an upper limit of {code_test.upper:.2%}."
        )
    if has_code and not test_code:
        warnings.append("Code skipped because training folds projected low certification power.")
    if model is not None and novelty is not None:
        planned_scores: list[tuple[ScoredPrediction | None, str]] = []
        if n >= need:
            request_key = (
                code_enabled,
                rule_thresholds,
                min_repeats,
                min_support,
                min_precision,
                plan_key,
            )
            if _training_plans is not None and request_key in _training_plans.requests:
                planned_scores = _training_plans.requests[request_key]
            else:
                planned_scores = _out_of_fold_scores(
                    train,
                    seed,
                    k,
                    k_min,
                    char_ngrams,
                    build_code if code_enabled else None,
                    encoder,
                    normalize_by_class=training_novelty,
                    rule_thresholds=rule_thresholds,
                )
                if _training_plans is not None:
                    _training_plans.requests[request_key] = planned_scores
        sequence = candidate_sequence(
            planned_scores,
            n,
            model_epsilon,
            test_delta,
            semantic=encoder is not None,
            max_power_start=encoder is not None or small_data == "max_power",
            learned_candidates=(
                semantic_candidates(class_folds, normalize_by_class=training_novelty)
                if encoder is not None
                else None
            ),
            anchor_epsilon=EMBEDDING.planning_target_error if encoder is not None else None,
            prefer_expected_coverage=bool(class_folds),
        )
        if sequence:
            predictions, distances = novelty.signals(
                model, [row.normalized_input for row in certification_rows]
            )
            scored = _score(predictions, distances, novelty.calibration)
            if code_enabled:
                scored = [
                    require_rule_familiarity(score, code, text, rule_thresholds)
                    for score, text in zip(scored, texts, strict=True)
                ]
            selection = fixed_sequence(
                sequence,
                [
                    (None if code_enabled and answer is not None else score, row.output)
                    for row, score, answer in zip(
                        certification_rows, scored, code_answers, strict=True
                    )
                ],
                model_epsilon,
                test_delta,
                prefer_coverage=encoder is not None,
            )
            thresholds, model_test = selection.thresholds, selection.passing
            if selection.failed is not None:
                warnings.append(
                    "Model threshold search stopped at the first failed test "
                    f"({selection.failed.accepted:,} accepted, "
                    f"upper limit {selection.failed.upper:.2%})."
                )
        elif n >= need:
            warnings.append(
                "Out-of-fold estimates did not identify a model threshold with enough "
                "projected evidence to certify."
            )
    if thresholds is None:
        warnings.append("Model disabled because no threshold pair was certified.")
    if not code_enabled and thresholds is None:
        warnings.append("Every production request will fall back to the teacher.")
    label_counts = dict(sorted(Counter(row.output for row in train).items()))
    if len(label_counts) == 1:
        warnings.append(
            "Training found one output label. Check that this log includes the outcomes you "
            "expect in production. Additional labels require representative teacher calls."
        )
    rare_count = sum(count < k_min for count in label_counts.values())
    if rare_count:
        warnings.append(f"{rare_count} training labels have fewer than {k_min} rows.")
    inconsistent = sum(
        len(group) - max(Counter(row.output for row in group).values()) for group in groups.values()
    )
    code_stats = TierStats(
        code_test.accepted if code_enabled and code_test is not None else 0,
        code_test.errors if code_enabled and code_test is not None else 0,
        n,
        code_test.upper if code_enabled and code_test is not None else None,
        code_test.upper if code_test is not None else None,
    )
    # Fixed-sequence tests certify epsilon. A selected raw confidence interval
    # may be optimistic at a smaller bound than the pre-specified epsilon.
    model_stats = TierStats(
        model_test.accepted if model_test else 0,
        model_test.errors if model_test else 0,
        n,
        target_error if model_test else None,
        model_test.upper if model_test else None,
    )
    upper_bounds = [
        stats.upper_bound for stats in (code_stats, model_stats) if stats.upper_bound is not None
    ]
    accepted = code_stats.accepted + model_stats.accepted
    combined = TierStats(
        accepted,
        (code_stats.errors or 0) + (model_stats.errors or 0),
        n,
        max(upper_bounds, default=None),
    )
    report = CompileReport(
        name,
        target_error,
        confidence,
        shadow_rate,
        seed,
        len(rows),
        len(groups),
        len(train),
        len(calibration),
        novelty_size,
        n,
        code_enabled,
        len(code.exact),
        len(code.rules),
        thresholds.to_dict() if thresholds is not None else None,
        label_counts,
        k_min,
        inconsistent / len(rows),
        {
            "code": code_stats,
            "model": model_stats,
            "cheap": combined,
            "fallback": TierStats(n - accepted, None, n, None),
        },
        tuple(warnings),
        model_backend="tfidf+bge" if encoder is not None else "tfidf",
    )
    label_error_bounds = {}
    tier_label_error_bounds: dict[str, dict[str, float]] = {}
    if shadow_rate:
        accepted_by_label: Counter[str] = Counter()
        errors_by_label: Counter[str] = Counter()
        tier_counts: Counter[tuple[str, str]] = Counter()
        tier_errors: Counter[tuple[str, str]] = Counter()
        for index, row in enumerate(certification_rows):
            code_answer = code_answers[index] if code_enabled else None
            if code_answer is not None:
                tier, label = "code", code_answer[0]
            elif thresholds is not None and scored[index].rejection(thresholds) is None:
                tier, label = "model", scored[index].label
            else:
                continue
            accepted_by_label[label] += 1
            errors_by_label[label] += label != row.output
            tier_counts[tier, label] += 1
            tier_errors[tier, label] += label != row.output
        # For each assumed code decision the sequence is fixed independently of
        # certification labels. Cover both branches and every possible selected
        # prefix endpoint (including no model) to account for policy selection.
        bound_delta = delta / ((2 if test_code else 1) * len(label_counts) * (len(sequence) + 1))
        label_error_bounds = {
            label: clopper_pearson_upper(errors_by_label[label], count, bound_delta)
            for label, count in accepted_by_label.items()
        }
        # Give the two tier-conditioned families a separate delta, divided
        # between tiers, so the pooled thresholds keep their original budget.
        for (tier, label), count in tier_counts.items():
            tier_label_error_bounds.setdefault(tier, {})[label] = clopper_pearson_upper(
                tier_errors[tier, label], count, bound_delta / 2
            )

    monitor = None
    if (fallback is not None or async_fallback is not None) and shadow_rate:
        monitor = ShadowMonitor(
            fallback,
            shadow_rate,
            target_error,
            delta,
            max(100, minimum_zero_error_count(target_error, delta)),
            seed=seed,
            log=log,
            labels=tuple(label_counts),
            label_error_bounds=label_error_bounds,
            tier_label_error_bounds=tier_label_error_bounds,
        )
    if encoder is not None and _prepared_encoder is None:
        encoder.finish()
    return CompiledStep(
        name,
        code,
        model if thresholds is not None or (code_enabled and rule_thresholds is not None) else None,
        novelty
        if thresholds is not None or (code_enabled and rule_thresholds is not None)
        else None,
        thresholds,
        report,
        _data_hash(rows),
        fallback,
        monitor,
        log=log,
        async_fallback=async_fallback,
        rule_thresholds=rule_thresholds if code_enabled else None,
        label_error_bounds=label_error_bounds,
        tier_label_error_bounds=tier_label_error_bounds,
    )
