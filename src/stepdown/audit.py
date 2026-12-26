"""Offline savings audits of imported classification logs."""

from __future__ import annotations

import json
import os
import tempfile
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from hashlib import sha256
from html import escape
from math import ceil, isfinite
from pathlib import Path
from random import Random
from statistics import median
from typing import Any

from . import __version__
from .artifact import _digest
from .calibrate import minimum_zero_error_count
from .compiler import _TrainingPlans, compile_step
from .consistency import teacher_consistency
from .errors import NotEnoughData
from .importers import ImportedLogs
from .importers.redact import REDACTORS, make_redactor
from .split import group_records
from .store import Record
from .tiers.embedding import LocalEncoder

AUDIT_SCHEMA_VERSION = 2
_SEEDS = (0, 1, 2)
_FRACTIONS = (0.25, 0.50, 1.0)
_MARKDOWN_CHARACTERS = str.maketrans({c: f"&#{ord(c)};" for c in "`*_[]|~\\"})


@dataclass(frozen=True)
class AuditCosts:
    """Monthly volume and per-call costs in dollars."""

    monthly_calls: int
    teacher_cost_per_call: float
    shadow_rate: float = 0.02
    local_cost_per_call: float = 0.0

    def __post_init__(self) -> None:
        prices = (self.teacher_cost_per_call, self.local_cost_per_call)
        if self.monthly_calls < 0 or any(not isfinite(price) or price < 0 for price in prices):
            raise ValueError("Monthly calls and per-call costs must be finite and nonnegative.")
        if not 0 <= self.shadow_rate <= 1:
            raise ValueError("Shadow rate must be between zero and one.")

    def savings(self, coverage: float) -> float:
        """Return expected monthly savings less shadow and local inference costs."""
        if not 0 <= coverage <= 1:
            raise ValueError("Coverage must be between zero and one.")
        return (
            self.monthly_calls
            * coverage
            * (self.teacher_cost_per_call * (1 - self.shadow_rate) - self.local_cost_per_call)
        )


def _profile(
    records: Sequence[Record],
    variants: dict[str, int],
    teachers: dict[str, int],
    examples: bool,
    show_labels: bool,
) -> dict[str, Any]:
    groups = group_records(records)
    distribution = Counter(row.output for row in records)
    repeat_rows = sum(len(rows) for rows in groups.values() if len(rows) > 1)
    inconsistent = sum(
        len(rows) - max(Counter(row.output for row in rows).values()) for rows in groups.values()
    )
    redact = make_redactor(REDACTORS)
    labels: list[dict[str, Any]] = [
        {
            "label_id": f"label-{i}",
            "count": count,
            "distinct_raw_outputs": variants[label],
            **({"name": redact(label)} if show_labels or examples else {}),
        }
        for i, (label, count) in enumerate(distribution.most_common(30), 1)
    ]
    result: dict[str, Any] = {
        "rows": len(records),
        "date_range": _date_range(records),
        "distinct_inputs": len(groups),
        "distinct_labels": len(distribution),
        "repeat_rate": (len(records) - len(groups)) / len(records),
        "teacher_self_inconsistency": inconsistent / len(records),
        "teacher_self_inconsistency_on_repeats": inconsistent / repeat_rows
        if repeat_rows
        else None,
        "labels": labels,
        "long_tail_labels": max(0, len(distribution) - 30),
        "long_tail_rows": len(records) - sum(item["count"] for item in labels),
        "teachers": [
            {
                "teacher_id": f"teacher-{i}",
                "count": count,
                **({"name": redact(name)[:80]} if examples else {}),
            }
            for i, (name, count) in enumerate(Counter(teachers).most_common(), 1)
        ],
        "unknown_teacher_rows": len(records) - sum(teachers.values()),
    }
    if examples:
        result["examples"] = [
            {"input": redact(r.input)[:160], "output": redact(r.output)[:80]} for r in records[:3]
        ]
    return result


def _date_range(records: Sequence[Record]) -> dict[str, str] | None:
    dates: list[date] = []
    for record in records:
        try:
            timestamp = record.ts
            if len(timestamp) in (10, 13) and timestamp.isascii() and timestamp.isdecimal():
                seconds = int(timestamp) / (1000 if len(timestamp) == 13 else 1)
                value = datetime.fromtimestamp(seconds, tz=timezone.utc)
            else:
                if timestamp.endswith("Z"):
                    timestamp = timestamp[:-1] + "+00:00"
                value = datetime.fromisoformat(timestamp)
        except (ValueError, OverflowError, OSError):
            continue
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc)
        dates.append(value.date())
    return {"start": min(dates).isoformat(), "end": max(dates).isoformat()} if dates else None


def _band(values: Sequence[float]) -> dict[str, float]:
    return {"low": min(values), "mid": median(values), "high": max(values)}


def _budget_result(
    step_id: str,
    rows: Sequence[Record],
    epsilon: float,
    costs: AuditCosts | None,
    encoder: LocalEncoder | None,
    root: Path,
    plans: _TrainingPlans,
) -> dict[str, Any]:
    curve: list[dict[str, Any]] = []
    artifact = None
    for fraction in _FRACTIONS:
        results: list[dict[str, Any]] = []
        size = max(1, round(len(rows) * fraction))
        for seed in _SEEDS:
            indices = (
                sorted(Random(seed).sample(range(len(rows)), size)) if size < len(rows) else ()
            )
            sample = [rows[i] for i in indices] if indices else rows
            try:
                compiled = compile_step(
                    step_id,
                    sample,
                    target_error=epsilon,
                    shadow_rate=costs.shadow_rate if costs is not None else 0.02,
                    seed=seed,
                    _prepared_encoder=encoder,
                    _training_plans=plans,
                )
            except NotEnoughData as exc:
                results.append(
                    {
                        "seed": seed,
                        "coverage": 0.0,
                        "certified_bound": None,
                        "warnings": [str(exc)],
                        "tiers": {},
                    }
                )
                continue
            summary = compiled.report
            results.append(
                {
                    "seed": seed,
                    "coverage": summary.coverage,
                    "certified_bound": summary.tiers["cheap"].upper_bound,
                    "warnings": list(summary.warnings),
                    "tiers": {key: tier.to_dict() for key, tier in summary.tiers.items()},
                }
            )
            if fraction == 1.0 and seed == _SEEDS[0]:
                destination = root / f"compiled-eps-{epsilon:g}"
                compiled.save(destination)
                artifact = destination.name
        curve.append(
            {
                "fraction": fraction,
                "rows": size,
                "seeds": results,
                "coverage": _band([point["coverage"] for point in results]),
            }
        )
    full = curve[-1]["seeds"]
    coverage = curve[-1]["coverage"]
    return {
        "target_error": epsilon,
        "artifact": artifact,
        "artifact_seed": _SEEDS[0],
        "certification": full[0],
        "coverage": coverage,
        "monthly_savings_usd": {point: costs.savings(value) for point, value in coverage.items()}
        if costs is not None
        else None,
        "data_sufficiency": curve,
        "sufficiency": _sufficiency(curve, epsilon),
    }


def _sufficiency(curve: list[dict[str, Any]], epsilon: float) -> dict[str, Any]:
    full = curve[-1]
    first = next((point for point in curve if point["coverage"]["high"] > 0), None)
    if first is None:
        # Approximate the logged-row floor using the nominal request split.
        # 30% is held out, and model tests use 75% of those requests.
        floors = {
            "exact_only": ceil(minimum_zero_error_count(epsilon, 0.05) / 0.30),
            "model_only": ceil(minimum_zero_error_count(epsilon, 0.05) / 0.225),
            "model_with_code_screened_in": ceil(
                minimum_zero_error_count(epsilon, 0.05 / 3) / 0.225
            ),
        }
        return {
            "status": "no_coverage",
            "best_case_logged_rows": floors,
            "statement": (
                f"No local coverage certified at {100 * epsilon:.10g}% target error "
                f"in runs with up to {full['rows']:,} logged requests. "
                "Approximate best-case floors assume zero disagreements and acceptance of "
                f"every certification request. The model needs about {floors['model_only']:,} "
                f"logged requests with the full confidence budget or "
                f"{floors['model_with_code_screened_in']:,} when code is screened in "
                f"and the budget is split three ways. An exact-only test can use the full "
                f"holdout and has a floor of about {floors['exact_only']:,}. "
                "Partial acceptance or disagreements require more data."
            ),
        }
    if full["coverage"]["high"] == 0:
        return {
            "status": "inconsistent",
            "statement": (
                f"Some runs certified local coverage at {first['rows']:,} rows. "
                f"Full-data runs at {full['rows']:,} rows certified no local coverage."
            ),
        }
    rows = first["rows"]
    prior = max((point["rows"] for point in curve if point["rows"] < rows), default=None)
    interval = f"between {prior:,} and {rows:,} rows" if prior is not None else f"by {rows:,} rows"
    return {
        "status": "coverage_observed",
        "prior_rows": prior,
        "first_rows": rows,
        "statement": f"Coverage first appeared {interval} in the measured runs.",
    }


def _provenance(source_hash: str, encoder: LocalEncoder | None) -> dict[str, Any]:
    root = Path(__file__).resolve().parent
    digest = sha256()
    for path in sorted(root.rglob("*.py")):
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "core_source_sha256": digest.hexdigest(),
        "input_sha256": source_hash,
        "encoder_sha256": {
            name: _digest(encoder.directory / name) for name in ("model.onnx", "tokenizer.json")
        }
        if encoder is not None
        else None,
    }


def _literal(value: str) -> str:
    return escape(" ".join(value.split())).translate(_MARKDOWN_CHARACTERS)


def _markdown(report: dict[str, Any]) -> str:
    privacy = report["privacy"]
    text = [
        "# Stepdown savings audit",
        "",
        f"**Privacy.** Read {_literal(privacy['source'])} locally. No data left this machine.",
        f"Input redactors applied {', '.join(privacy['redactors']) or 'none'}.",
        "Keep compiled artifacts private because they contain training-derived data.",
        "",
        "Certificates assume independent requests and compare against normalized labels.",
        "Coverage is measured on certification splits. The low, median and high values "
        "come from three split and subsampling seeds.",
        *(
            [
                "Monthly savings = monthly calls × coverage × "
                "(teacher cost per call × (1 − shadow rate) − local cost per call).",
                "This assumes the sample's traffic mix. Fallback-only costs are excluded.",
            ]
            if report["cost_model"] is not None
            else [
                "Savings are not estimated. Pass --teacher-cost-per-call and --monthly-calls "
                "to add them."
            ]
        ),
        "",
        f"Rows read {report['import']['rows_read']:,}. "
        f"Dropped rows {sum(report['import']['dropped'].values()):,}.",
    ]
    for reason, count in sorted(report["import"]["dropped"].items()):
        text.append(f"- {reason.replace('_', ' ')} · {count:,}")
    diagnostics = report["import"]
    text.append(f"Imported groups {diagnostics['group_count']:,}.")
    for size, count in diagnostics["group_size_distribution"].items():
        text.append(f"- {count:,} group(s) with {size:,} rows")
    for warning in diagnostics["warnings"]:
        text.append(f"- {_literal(warning)}")
    for group in report["steps"]:
        profile = group["profile"]
        dates = profile["date_range"]
        text.extend(
            [
                "",
                f"## {_literal(group['step_id'])}",
                "",
                f"{profile['rows']:,} rows, {profile['distinct_inputs']:,} distinct inputs, "
                f"{profile['distinct_labels']:,} labels. Repeat rate {profile['repeat_rate']:.1%}.",
                f"Teacher self-inconsistency {profile['teacher_self_inconsistency']:.2%}.",
                *([f"Log dates {dates['start']} to {dates['end']}."] if dates else []),
                "",
                "| Label | Rows | Distinct raw variants |",
                "| --- | ---: | ---: |",
            ]
        )
        for label in profile["labels"]:
            name = _literal(label.get("name", label["label_id"]))
            text.append(f"| {name} | {label['count']:,} | {label['distinct_raw_outputs']} |")
        consistency = group["teacher_consistency"]
        text.extend(["", "### Teacher consistency", ""])
        for name, key in (
            ("Near-duplicate inputs", "near_distinct"),
            ("Exact text repeats", "exact_literal"),
            ("Exact normalized repeats", "exact_normalized"),
        ):
            sample = consistency[key]
            rate = "N/A" if sample["rate"] is None else f"{sample['rate']:.2%}"
            text.append(
                f"- {name} showed {rate} disagreement "
                f"({sample['disagreements']:,} of {sample['pairs']:,} logged answer pairs)."
            )
        exposed = consistency["rows_in_conflicting_inputs"]
        text.append(
            f"- {exposed:,} rows ({exposed / profile['rows']:.2%}) participate "
            "in a conflicting pair. Use this share to assess exposure to conflicting labels."
        )
        repeat_rows = consistency["repeat_rows"]
        repeat_share = repeat_rows / profile["rows"]
        evidence = (
            f"{repeat_rows:,} of {profile['rows']:,} rows ({repeat_share:.2%}) "
            "had normalized repeats"
        )
        for estimate in consistency["exact_only_empirical_coverage_ceiling"]:
            budget = estimate["target_error"]
            ceiling = estimate["optimistic_coverage"]
            if ceiling is None:
                floor = consistency["minimum_repeat_share_for_ceiling"]
                text.append(
                    f"- At ε={budget:.2%}, not enough repeats to estimate a coverage ceiling "
                    f"({evidence}, minimum {floor:.0%})."
                )
            else:
                text.append(
                    f"- At ε={budget:.2%}, exact-repeat disagreement alone "
                    f"gives an optimistic empirical coverage ceiling of {ceiling:.2%} "
                    f"({evidence})."
                )
        text.append(
            "Near pairs use word unigram/bigram TF-IDF cosine ≥ 0.90 on distinct normalized "
            "inputs. The ceiling assumes perfect majority prediction, fractional routing "
            "and the observed label mix. It excludes near-pair conflicts and sampling uncertainty."
        )
        text.extend(
            [
                "",
                f"Long tail {profile['long_tail_labels']} labels "
                f"across {profile['long_tail_rows']:,} rows.",
            ]
        )
        for teacher in profile["teachers"]:
            text.append(
                f"- {_literal(teacher.get('name', teacher['teacher_id']))} · {teacher['count']:,}"
            )
        if profile["distinct_labels"] == 1:
            text.append("One label was found. Confirm this is the intended output field.")
        if "examples" in profile:
            text.extend(["", "Redacted examples", ""])
            for pair in profile["examples"]:
                text.append(f"- {_literal(pair['input'])} → {_literal(pair['output'])}")
        for result in group["budgets"]:
            cert = result["certification"]
            bound = cert["certified_bound"]
            savings = result["monthly_savings_usd"]
            coverage = result["coverage"]
            budget = f"{100 * result['target_error']:.10g}%"
            artifact = (
                f"Saved artifact uses seed {result['artifact_seed']}. "
                if result["artifact"] is not None
                else ""
            )
            text.extend(
                [
                    "",
                    f"### Error budget {budget}",
                    "",
                    "Coverage · "
                    + ", ".join(f"{name} {coverage[name]:.1%}" for name in ("low", "mid", "high"))
                    + ".",
                    *(
                        [
                            "Monthly savings in USD at the corresponding coverage · "
                            + ", ".join(f"{savings[name]:,.2f}" for name in ("low", "mid", "high"))
                            + "."
                        ]
                        if savings is not None
                        else []
                    ),
                    artifact
                    + (
                        f"Certified disagreement ≤ {budget} on seed {result['artifact_seed']}."
                        if bound is not None
                        else f"Seed {result['artifact_seed']} certified no local route."
                    ),
                ]
            )
            for tier, value in cert["tiers"].items():
                if tier != "cheap":
                    text.append(f"- {tier} coverage {value['coverage']:.1%}")
            for warning in cert["warnings"]:
                text.append(f"- {_literal(warning)}")
            text.extend(["", "| Logged rows | Low | Mid | High |", "| ---: | ---: | ---: | ---: |"])
            for point in result["data_sufficiency"]:
                band = point["coverage"]
                text.append(
                    f"| {point['rows']:,} | {band['low']:.1%} | {band['mid']:.1%} | "
                    f"{band['high']:.1%} |"
                )
            text.extend(["", result["sufficiency"]["statement"]])
    return "\n".join(text) + "\n"


def write_audit(
    logs: ImportedLogs,
    *,
    source: str | Path,
    out: str | Path,
    errors: Sequence[float],
    costs: AuditCosts | None = None,
    embedding_model: str | Path | None = None,
    encoding_cache: str | Path | None = None,
    show_examples: bool = False,
    show_labels: bool = False,
    _source_hash: str | None = None,
) -> dict[str, Any]:
    """Write a versioned offline audit and its seed-zero artifacts atomically."""
    if not errors or len(set(errors)) != len(errors) or any(not 0 < e < 1 for e in errors):
        raise ValueError("Provide distinct comma-separated error budgets between zero and one.")
    target = Path(out).absolute()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise FileExistsError(f"Audit destination is not empty: {target}. Choose a new directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    model_path = (
        embedding_model if embedding_model is not None else os.getenv("STEPDOWN_EMBEDDING_MODEL")
    )
    encoder = None
    if model_path:
        encoder = (
            LocalEncoder(model_path, cache=encoding_cache)
            if encoding_cache
            else LocalEncoder(model_path)
        )
    report: dict[str, Any] = {
        "schema_version": AUDIT_SCHEMA_VERSION,
        "stepdown_version": __version__,
        "provenance": _provenance(_source_hash or _digest(Path(source)), encoder),
        "privacy": {
            "source": Path(source).name,
            "processed_locally": True,
            "redactors": list(logs.redactors),
            "examples_included": show_examples,
            "labels_included": show_labels or show_examples,
        },
        "import": {
            "format": logs.format,
            "rows_read": logs.rows_read,
            "dropped": logs.dropped,
            "group_count": len(logs.groups),
            "group_size_distribution": logs.group_size_distribution,
            "warnings": list(logs.warnings),
            "truncated_after_row": logs.truncated_after_row,
        },
        "cost_model": asdict(costs) if costs is not None else None,
        "steps": [],
    }
    with tempfile.TemporaryDirectory(prefix=".stepdown-audit-", dir=target.parent) as temporary:
        staging = Path(temporary) / "audit"
        staging.mkdir()
        for step_id, rows in logs.groups.items():
            root = staging if len(logs.groups) == 1 else staging / step_id
            root.mkdir(exist_ok=True)
            if encoder is not None:
                encoder.prepare([row.normalized_input for row in rows])
            plans = _TrainingPlans()
            try:
                budgets = [
                    _budget_result(step_id, rows, e, costs, encoder, root, plans) for e in errors
                ]
            finally:
                if encoder is not None:
                    encoder.finish()
            if root != staging:
                for budget in budgets:
                    if budget["artifact"] is not None:
                        budget["artifact"] = f"{step_id}/{budget['artifact']}"
            report["steps"].append(
                {
                    "step_id": step_id,
                    "profile": _profile(
                        rows,
                        logs.label_variants[step_id],
                        logs.teacher_counts[step_id],
                        show_examples,
                        show_labels,
                    ),
                    "budgets": budgets,
                    "teacher_consistency": teacher_consistency(rows, errors),
                }
            )
        (staging / "report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        (staging / "report.md").write_text(_markdown(report), encoding="utf-8")
        os.rename(staging, target)
    return report
