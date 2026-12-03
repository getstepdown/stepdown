"""Finite JSON output schemas and independent certification of combined routes."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .calibrate import Trial, minimum_zero_error_count
from .errors import NotEnoughData
from .monitor import LogEvent, ShadowMonitor
from .normalize import NORMALIZATION_VERSION
from .report import CompileReport, TierStats
from .runtime import CompiledStep, _CheapResult
from .split import split_records
from .step import AsyncTeacher, Teacher
from .store import Record
from .tiers.rules import CodeTier

FIELD_PROPOSAL_BACKEND = "structured-field-proposal"
_MAX_FIELDS = 100


def _encode(value: object) -> str:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    )


def _vocabulary(value: Any, *, field: bool) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise ValueError("An enum needs a nonempty list of distinct finite scalar values.")
    if field:
        valid = all(isinstance(item, (str, int, bool, float)) for item in value)
    else:
        valid = all(isinstance(item, str) and item for item in value)
    if not valid:
        raise ValueError("Use scalar enum values for fields and nonempty strings for vocabulary.")
    encoded = tuple(_encode(item) if field else item for item in value)
    if len(set(encoded)) != len(encoded):
        raise ValueError("Enum values must be distinct.")
    return encoded


@dataclass(frozen=True)
class OutputSchema:
    """Validated subset of JSON Schema for finite objects, tag sets and strings."""

    source: dict[str, Any]
    kind: str
    fields: dict[str, tuple[str, ...]]

    @classmethod
    def parse(cls, source: Mapping[str, Any]) -> OutputSchema:
        if not isinstance(source, Mapping):
            raise ValueError("Output schema must be a JSON object.")
        kind = source.get("type")
        fields: dict[str, tuple[str, ...]]
        if kind == "object" and source.keys() <= {
            "type",
            "properties",
            "required",
            "additionalProperties",
        }:
            properties = source.get("properties")
            if not isinstance(properties, dict) or not 1 <= len(properties) <= _MAX_FIELDS:
                raise ValueError("An object schema needs between 1 and 100 enum or boolean fields.")
            if not all(isinstance(name, str) and name for name in properties):
                raise ValueError("Object schema field names must be nonempty strings.")
            if source.get("additionalProperties", False) is not False:
                raise ValueError("Object schemas require additionalProperties=false.")
            required = source.get("required", list(properties))
            if (
                not isinstance(required, list)
                or not all(isinstance(key, str) for key in required)
                or sorted(required) != sorted(properties)
            ):
                raise ValueError("All object schema fields must be required.")
            fields = {}
            for name, definition in sorted(properties.items()):
                if definition == {"type": "boolean"}:
                    fields[name] = ("false", "true")
                elif isinstance(definition, dict) and definition.keys() == {"enum"}:
                    fields[name] = _vocabulary(definition["enum"], field=True)
                else:
                    raise ValueError("Object schemas support only enum and boolean fields.")
        elif kind == "array" and source.keys() <= {"type", "items", "uniqueItems"}:
            items = source.get("items")
            if not isinstance(items, dict) or items.keys() != {"enum"}:
                raise ValueError("A multi-label array needs an items enum of known string tags.")
            if source.get("uniqueItems", True) is not True:
                raise ValueError("Multi-label arrays require uniqueItems=true.")
            tags = _vocabulary(items["enum"], field=False)
            if len(tags) > _MAX_FIELDS:
                raise ValueError("Multi-label schemas support at most 100 tags.")
            fields = {tag: ("false", "true") for tag in sorted(tags)}
        elif kind == "string" and source.keys() == {"type", "enum"}:
            fields = {"value": _vocabulary(source["enum"], field=False)}
        else:
            raise ValueError(
                "Use an object of enum or boolean fields, a tag array, or a string enum."
            )
        return cls(json.loads(_encode(dict(source))), kind, fields)

    def labels(self, value: str) -> dict[str, str]:
        """Validate one teacher answer and return classifier labels for its components."""
        if self.kind == "string":
            labels = {"value": value}
        else:
            decoded = json.loads(value)
            if self.kind == "object":
                if not isinstance(decoded, dict) or decoded.keys() != self.fields.keys():
                    raise ValueError("Output must contain exactly the declared object fields.")
                labels = {name: _encode(decoded[name]) for name in self.fields}
            else:
                if not isinstance(decoded, list) or not all(
                    isinstance(tag, str) for tag in decoded
                ):
                    raise ValueError("Output must be an array of string tags.")
                if len(set(decoded)) != len(decoded) or set(decoded) - self.fields.keys():
                    raise ValueError("Output has duplicate or unknown tags.")
                selected = set(decoded)
                labels = {tag: "true" if tag in selected else "false" for tag in self.fields}
        if any(label not in self.fields[name] for name, label in labels.items()):
            raise ValueError("Output contains a value outside the declared schema.")
        return labels

    def render(self, fields: Mapping[str, str]) -> str:
        """Return canonical JSON for a local answer or a plain vocabulary string."""
        if self.kind == "string":
            return fields["value"]
        if self.kind == "array":
            return _encode([name for name, value in fields.items() if value == "true"])
        return _encode({name: json.loads(value) for name, value in fields.items()})

    def comparison(self, output: str) -> str:
        try:
            return self.render(self.labels(output))
        except (ValueError, RecursionError):
            return output


def _propose(
    fields: Mapping[str, CompiledStep], text: str
) -> tuple[dict[str, str] | None, float | None, float | None]:
    return _combine_fields((name, compiled._cheap(text)) for name, compiled in fields.items())


def _combine_fields(
    results: Iterable[tuple[str, _CheapResult]],
) -> tuple[dict[str, str] | None, float | None, float | None]:
    values = {}
    confidences = []
    novelty = []
    for name, (answer, _, confidence, p_value, _) in results:
        if answer is None:
            return None, confidence, p_value
        values[name] = answer
        if confidence is not None:
            confidences.append(confidence)
        if p_value is not None:
            novelty.append(p_value)
    return values, min(confidences, default=None), min(novelty, default=None)


class StructuredStep(CompiledStep):
    """A finite JSON policy that answers only when all components accept."""

    def __init__(
        self,
        schema: OutputSchema,
        fields: dict[str, CompiledStep],
        report: CompileReport,
        data_hash: str,
        fallback: Teacher | None = None,
        *,
        log: LogEvent | None = None,
        disabled_tiers: tuple[str, ...] = (),
        async_fallback: AsyncTeacher | None = None,
        monitor_key: str | None = None,
        normalization_version: int = NORMALIZATION_VERSION,
    ) -> None:
        self.output_schema = schema
        self._fields = fields
        monitor = None
        if (
            (fallback is not None or async_fallback is not None)
            and report.shadow_rate
            and report.coverage
            and report.target_error < 1
        ):
            delta = 1 - report.confidence
            monitor = ShadowMonitor(
                (lambda text: schema.comparison(fallback(text))) if fallback is not None else None,
                report.shadow_rate,
                report.target_error,
                delta,
                max(100, minimum_zero_error_count(report.target_error, delta)),
                seed=report.seed,
                log=log,
            )
            monitor._restore(list(disabled_tiers))
        super().__init__(
            report.name,
            CodeTier({}, ()),
            None,
            None,
            None,
            report,
            data_hash,
            fallback,
            monitor,
            log=log,
            disabled_tiers=disabled_tiers,
            async_fallback=async_fallback,
            monitor_key=monitor_key,
            normalization_version=normalization_version,
        )

    def _cheap(self, text: str) -> tuple[str | None, str, float | None, float | None, str | None]:
        if not self.report.coverage or self._disabled("model"):
            return None, "fallback", None, None, "structured_not_certified_or_disabled"
        return self._assemble(_propose(self._fields, text))

    def _assemble(
        self, proposal: tuple[dict[str, str] | None, float | None, float | None]
    ) -> _CheapResult:
        fields, confidence, p_value = proposal
        if fields is None:
            return None, "fallback", confidence, p_value, "structured_field_abstained"
        return self.output_schema.render(fields), "model", confidence, p_value, None

    def _comparison_key(self, answer: str) -> str:
        return self.output_schema.comparison(answer)

    def _cheap_many(self, texts: Sequence[str]) -> list[_CheapResult]:
        if not self.report.coverage or self._disabled("model"):
            return [(None, "fallback", None, None, "structured_not_certified_or_disabled")] * len(
                texts
            )
        by_field = [compiled._cheap_many(texts) for compiled in self._fields.values()]
        return [
            self._assemble(_combine_fields(zip(self._fields, batch, strict=True)))
            for batch in zip(*by_field, strict=True)
        ]


def _certify(
    schema: OutputSchema,
    predictions: Sequence[tuple[dict[str, str] | None, dict[str, str]]],
    epsilon: float,
    delta: float,
    budgets: Mapping[str, float] | None,
) -> tuple[Trial, dict[str, Trial], float | None]:
    if budgets is None:
        joint = Trial.from_answers(
            [
                (
                    schema.render(candidate) if candidate is not None else None,
                    schema.render(expected),
                )
                for candidate, expected in predictions
            ],
            delta,
        )
        return joint, {}, joint.upper if joint.upper <= epsilon else None
    fields = {
        name: Trial.from_answers(
            [
                (candidate[name] if candidate is not None else None, expected[name])
                for candidate, expected in predictions
            ],
            delta / len(budgets),
        )
        for name in budgets
    }
    accepted = sum(candidate is not None for candidate, _ in predictions)
    errors = sum(
        candidate is not None and candidate != expected for candidate, expected in predictions
    )
    upper = min(1.0, sum(test.upper for test in fields.values()))
    joint = Trial(accepted, errors, upper)
    return (
        joint,
        fields,
        upper if all(fields[field].upper <= budgets[field] for field in fields) else None,
    )


def compile_structured(
    name: str,
    rows: Sequence[Record],
    schema: OutputSchema,
    fit_field: Callable[[str, list[Record], float, int], CompiledStep],
    *,
    fallback: Teacher | None,
    async_fallback: AsyncTeacher | None,
    epsilon: float,
    confidence: float,
    calib_fraction: float,
    seed: int,
    shadow_rate: float,
    certification: str,
    field_errors: Mapping[str, float] | None,
    log: LogEvent | None,
    data_hash: str,
) -> StructuredStep:
    """Fit field policies on training requests, then test their common acceptance event."""
    if certification not in ("joint", "per-field"):
        raise ValueError("Structured certification must be 'joint' or 'per-field'.")
    if field_errors is not None and certification != "per-field":
        raise ValueError("Field error budgets require per-field certification.")
    if schema.kind == "array" and certification != "joint":
        raise ValueError("Multi-label tag sets require joint certification.")
    budgets = (
        dict(field_errors or dict.fromkeys(schema.fields, epsilon))
        if certification != "joint"
        else None
    )
    if budgets is not None and (
        budgets.keys() != schema.fields.keys()
        or any(not 0 < value < 1 for value in budgets.values())
    ):
        raise ValueError("Provide an error budget between zero and one for every field.")
    parsed = []
    for index, row in enumerate(rows, 1):
        try:
            parsed.append((row, schema.labels(row.output)))
        except (ValueError, RecursionError) as exc:
            reason = (
                "output JSON is malformed" if isinstance(exc, json.JSONDecodeError) else str(exc)
            )
            raise ValueError(
                f"Teacher output on row {index} does not match output_schema. {reason}"
            ) from exc
    if parsed and len({schema.render(values) for _, values in parsed}) == 1:
        raise NotEnoughData(
            f"All {len(rows):,} logged requests contain one distinct answer. "
            "Collect representative logs containing at least two distinct answers before compiling."
        )
    train, holdout = split_records(parsed, calib_fraction, seed)
    if len(train) < 200:
        raise NotEnoughData("Structured compilation needs at least 200 rows in its training split.")
    fields = {
        name: fit_field(
            f"field-{index}",
            [Record(row.input, values[name]) for row, values in train],
            budgets[name] if budgets is not None else epsilon,
            len(holdout),
        )
        for index, name in enumerate(schema.fields)
    }
    delta = 1 - confidence
    joint, field_trials, bound = _certify(
        schema,
        [(_propose(fields, row.normalized_input)[0], values) for row, values in holdout],
        epsilon,
        delta,
        budgets,
    )
    target = min(1.0, sum(budgets.values())) if budgets is not None else epsilon
    stats = TierStats(
        joint.accepted if bound is not None else 0,
        joint.errors if bound is not None else 0,
        len(holdout),
        bound,
        joint.upper,
    )
    warnings = [
        "All fields must answer; the independent test uses only requests accepted by every field."
    ]
    for name, allowed in schema.fields.items():
        observed = {values[name] for _, values in parsed}
        missing = len(set(allowed) - observed)
        if missing:
            warnings.append(
                f"Field {name!r} has {missing} declared values with zero logged requests."
            )
    if budgets is not None:
        warnings.append(f"The shadow monitor watches whole-object disagreement at {target:.2%}.")
        warnings.extend(
            f"Field {name!r} error budget {budgets[name]:.2%}; upper limit {trial.upper:.2%}."
            for name, trial in field_trials.items()
        )
    if bound is None:
        warnings.append("No structured route certified. Every request will use fallback.")
    groups: dict[str, Counter[str]] = {}
    for row, values in parsed:
        groups.setdefault(row.normalized_input, Counter())[schema.render(values)] += 1
    canonical = [schema.render(values) for _, values in train]
    inconsistency = sum(sum(group.values()) - max(group.values()) for group in groups.values())
    report = CompileReport(
        name,
        target,
        confidence,
        shadow_rate,
        seed,
        len(rows),
        len(groups),
        len(train),
        len(holdout),
        0,
        len(holdout),
        False,
        0,
        0,
        None,
        dict(sorted(Counter(canonical).items())),
        1,
        inconsistency / len(rows),
        {
            "code": TierStats(0, 0, len(holdout), None),
            "model": stats,
            "cheap": stats,
            "fallback": TierStats(len(holdout) - stats.accepted, None, len(holdout), None),
        },
        tuple(warnings),
        model_backend=f"structured-{certification}",
    )
    return StructuredStep(
        schema,
        fields,
        report,
        data_hash,
        fallback,
        log=log,
        async_fallback=async_fallback,
    )
