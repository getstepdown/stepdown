"""Compile-time coverage, disagreement, and savings summaries."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class TierStats:
    """Counts and disagreement for one route on the certification split."""

    accepted: int
    errors: int | None
    total: int
    upper_bound: float | None
    test_upper_bound: float | None = None

    @property
    def coverage(self) -> float:
        """Fraction of calibration inputs routed to the tier."""
        return self.accepted / self.total if self.total else 0.0

    @property
    def disagreement(self) -> float | None:
        """Observed disagreement conditional on an accepted answer, if any."""
        return self.errors / self.accepted if self.accepted and self.errors is not None else None

    def to_dict(self) -> dict[str, Any]:
        """Serialize counts, coverage, disagreement and bounds, e.g. `stats.to_dict()`."""
        return {**asdict(self), "coverage": self.coverage, "disagreement": self.disagreement}


@dataclass(frozen=True)
class CompileReport:
    """Compile summary available as `compiled.report`."""

    name: str
    target_error: float
    confidence: float
    shadow_rate: float
    seed: int
    records: int
    unique_inputs: int
    train_records: int
    calibration_records: int
    novelty_records: int
    certification_records: int
    code_enabled: bool
    exact_entries: int
    rules: int
    thresholds: dict[str, float] | None
    label_counts: dict[str, int]
    minimum_label_count: int
    teacher_inconsistency: float
    tiers: dict[str, TierStats]
    warnings: tuple[str, ...]
    certification_unit: str = "request"
    model_backend: str = "tfidf"

    @property
    def coverage(self) -> float:
        """Return combined local coverage, for example `compiled.report.coverage`."""
        return self.tiers["cheap"].coverage

    def estimate_savings(self, volume: int, cost_teacher: float, cost_cheap: float = 0.0) -> float:
        """Estimate savings in the same currency as costs, including expected shadow calls.

        Example:
            `report.estimate_savings(100_000, 0.002)`
        """
        if min(volume, cost_teacher, cost_cheap) < 0:
            raise ValueError("Volume and costs must be nonnegative.")
        return volume * self.coverage * (cost_teacher * (1 - self.shadow_rate) - cost_cheap)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable report, e.g. `compiled.report.to_dict()`."""
        return {
            **asdict(self),
            "coverage": self.coverage,
            "tiers": {name: stats.to_dict() for name, stats in self.tiers.items()},
            "warnings": list(self.warnings),
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> CompileReport:
        """Reconstruct a report serialized by `to_dict()`."""
        fields = dict(value)
        del fields["coverage"]
        fields["warnings"] = tuple(fields["warnings"])
        fields.setdefault("certification_unit", "normalized_input")
        fields["tiers"] = {
            name: TierStats(
                stats["accepted"],
                stats["errors"],
                stats["total"],
                stats["upper_bound"],
                stats["test_upper_bound"],
            )
            for name, stats in fields["tiers"].items()
        }
        return cls(**fields)

    def to_markdown(self) -> str:
        """Render a human-readable report, e.g. `print(compiled.report.to_markdown())`."""
        request_weighted = self.certification_unit == "request"
        unit = "requests" if request_weighted else "groups"
        scope = (
            "It assumes independent logged and future requests from the same distribution. "
            "Repeated inputs retain their frequency in the calibration sample. "
            "Correlated retries or sessions can invalidate this assumption."
            if request_weighted
            else "This artifact was certified on one representative request per independent "
            "normalized-input group. The bounds give each group equal weight."
        )
        lines = [
            f"# Compile report for {self.name}",
            "",
            f"Error budget {self.target_error:.2%} at {self.confidence:.2%} confidence.",
            f"Model backend `{self.model_backend}`.",
            f"Logged rows {self.records:,} across {self.unique_inputs:,} normalized inputs.",
            f"Train rows {self.train_records:,}. Held-out rows {self.calibration_records:,}.",
            f"Novelty reference {unit} {self.novelty_records:,}. "
            f"Certification {unit} {self.certification_records:,}.",
            f"Teacher self-inconsistency {self.teacher_inconsistency:.2%} of rows "
            "disagree with the most common label for their normalized input.",
            "",
            "| Route | Accepted | Coverage | Disagreement | Certified upper bound |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for name, stats in self.tiers.items():
            disagreement = "—" if stats.disagreement is None else f"{stats.disagreement:.2%}"
            bound = "—" if stats.upper_bound is None else f"{stats.upper_bound:.2%}"
            lines.append(
                f"| {name} | {stats.accepted:,} | {stats.coverage:.2%} | {disagreement} | {bound} |"
            )
        lines.extend(
            [
                "",
                f"Code enabled **{self.code_enabled}**. Exact entries {self.exact_entries:,}. "
                f"Mined rules {self.rules:,}.",
            ]
        )
        if self.thresholds is not None:
            confidence = self.thresholds["confidence"]
            novelty_p = self.thresholds["novelty_p"]
            lines.append(f"Model confidence ≥ {confidence:g} and novelty p-value ≥ {novelty_p:g}.")
            if "credit_novelty_p" in self.thresholds:
                credit_confidence = self.thresholds["credit_confidence"]
                credit_novelty = self.thresholds["credit_novelty_p"]
                lines.append(
                    f"At confidence ≥ {credit_confidence:g}, the novelty cutoff is "
                    f"{credit_novelty:.6g}."
                )
        lines.extend(
            [
                "",
                "## Label coverage",
                "",
                f"Model predictions require {self.minimum_label_count} training rows per label.",
                *[f"- `{label}` · {count:,}" for label, count in sorted(self.label_counts.items())],
                "",
                "## Estimated savings",
                "",
                f"At {self.shadow_rate:.2%} shadow sampling, "
                f"{self.coverage * (1 - self.shadow_rate):.2%} of teacher calls are avoided "
                "on traffic matching the certification sample.",
                f"At 100,000 calls, $0.002 per teacher call and zero marginal local cost, "
                f"estimated savings are ${self.estimate_savings(100_000, 0.002):,.2f}.",
                "",
                "## Guarantee scope",
                "",
                "The bound concerns disagreement with the teacher among local answers. " + scope,
                "Distribution shift, adversarial requests and teacher errors against ground truth "
                "are outside this bound.",
            ]
        )
        if self.warnings:
            lines.extend(["", "## Warnings", "", *[f"- {item}" for item in self.warnings]])
        return "\n".join(lines) + "\n"
