"""Explain, from a log alone, what limits local coverage."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random
from typing import Any

import numpy as np

from .calibrate import minimum_zero_error_count
from .errors import NotEnoughData
from .probabilities import read
from .store import Record
from .tiers.embedding import LocalEncoder
from .tiers.model import LocalModel

FOLDS = 3


def balance_warning(labels: Sequence[str]) -> str | None:
    """Flag a log whose label counts look capped or evened out.

    Real traffic rarely gives many labels exactly the same largest count. A
    certificate computed on evened-out rows does not describe traffic.
    """
    counts = Counter(labels)
    if len(counts) < 5:
        return None
    top = max(counts.values())
    at_top = sum(count == top for count in counts.values())
    if top < 20 or at_top < 5 or at_top < 0.25 * len(counts):
        return None
    return (
        f"{at_top} of {len(counts)} labels have exactly {top:,} rows, the largest count. "
        "This log looks class-balanced or capped per label. The bound holds only for traffic "
        "with these label shares. Compile on a random sample of your traffic instead."
    )


@dataclass(frozen=True)
class Diagnosis:
    """Out-of-fold estimates returned by `diagnose_log`. None of them is a certificate."""

    rows: int
    labels: int
    target_error: float
    model_disagreement: float
    optimistic_coverage: float
    needed_certification_rows: int
    certification_rows: int
    hidden_uncertainty: float | None
    disagreement_by_certainty: tuple[float, ...] | None
    repeat_conflict: float | None
    findings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Serialize, for example `json.dumps(diagnosis.to_dict())`."""
        return asdict(self)

    def to_text(self) -> str:
        """Render for a terminal, for example `print(diagnosis.to_text())`."""
        lines = [
            f"Rows {self.rows:,}, labels {self.labels:,}, budget {self.target_error:.2%}.",
            f"The local model disagrees with your LLM on {self.model_disagreement:.1%} of requests "
            "it has not seen.",
            f"Best case at this budget, before certification: {self.optimistic_coverage:.1%} "
            "answered locally.",
        ]
        if self.disagreement_by_certainty is not None:
            shown = " / ".join(f"{value:.1%}" for value in self.disagreement_by_certainty)
            lines.append(f"Disagreement by LLM certainty, surest to least sure quarter: {shown}.")
        if self.repeat_conflict is not None:
            lines.append(
                f"Repeated inputs got a minority answer in {self.repeat_conflict:.1%} of rows."
            )
        lines.extend(["", "What to do", *[f"- {item}" for item in self.findings]])
        return "\n".join(lines) + "\n"


def label_warnings(counts: Mapping[str, int]) -> list[str]:
    """Explain labels that look wrong: spelling variants of one label, or free text.

    Example:
        `label_warnings({"billing": 90, "Billing ": 10})`
    """
    result = []
    spellings: dict[str, list[str]] = {}
    for label in counts:
        spellings.setdefault(" ".join(label.split()).casefold(), []).append(label)
    mixed = [group for group in spellings.values() if len(group) > 1]
    if mixed:
        example = ", ".join(repr(label[:40]) for label in sorted(mixed[0])[:3])
        result.append(
            f"{len(mixed):,} label{'s are' if len(mixed) > 1 else ' is'} logged in several "
            f"spellings, such as {example}. They count "
            "as different answers, which lowers coverage. Clean your teacher's answers in one "
            "place, both when logging and in production."
        )
    rows = sum(counts.values())
    if rows and len(counts) > 0.5 * rows:
        result.append(
            f"The log has {len(counts):,} different answers in {rows:,} rows. That looks like free "
            "text. Stepdown needs a small, fixed set of labels. Check which field holds the label."
        )
    return result


def diagnose_log(
    records: Sequence[Record | tuple[str, str]],
    target_error: float = 0.01,
    confidence: float = 0.95,
    *,
    calib_fraction: float = 0.3,
    seed: int = 0,
    embedding_model: str | Path | None = None,
    encoder: LocalEncoder | None = None,
) -> Diagnosis:
    """Estimate what limits coverage: data, labels, the local model, or the LLM.

    Example:
        `print(diagnose_log(list(step.store), target_error=0.03).to_text())`
    """
    if not 0 < target_error < 1 or not 0 < confidence < 1 or not 0 < calib_fraction < 1:
        raise ValueError("Use an error budget, confidence and calibration share between 0 and 1.")
    rows = [row if isinstance(row, Record) else Record(*row) for row in records]
    counts = Counter(row.output for row in rows)
    if len(rows) < 200 or len(counts) < 2:
        raise NotEnoughData("Log at least 200 rows with two distinct answers before diagnosing.")
    Random(seed).shuffle(rows)
    owned = encoder is None and embedding_model is not None
    if encoder is None and embedding_model is not None:
        encoder = LocalEncoder(embedding_model)
    if encoder is not None and owned:
        encoder.prepare([row.normalized_input for row in rows])
    wrong, sure = np.ones(len(rows), dtype=bool), np.zeros(len(rows))
    for fold in range(FOLDS):
        held = np.arange(fold, len(rows), FOLDS)
        fit = [row for index, row in enumerate(rows) if index % FOLDS != fold]
        model = LocalModel.fit(fit, seed, encoder=encoder)
        if model is None:
            continue
        texts = [rows[index].normalized_input for index in held]
        semantic = encoder.encode(texts) if encoder is not None else None
        predictions = model.predict(model.transform(texts), semantic)
        for index, prediction in zip(held, predictions, strict=True):
            wrong[index] = prediction.label != rows[index].output
            sure[index] = prediction.confidence
    if encoder is not None and owned:
        encoder.finish()
    order = np.argsort(-sure, kind="stable")
    running = np.cumsum(wrong[order]) / np.arange(1, len(rows) + 1)
    passing = np.flatnonzero(running <= target_error)
    coverage = float((passing[-1] + 1) / len(rows)) if len(passing) else 0.0
    disagreement = float(wrong.mean())

    hidden: float | None = None
    quarters: tuple[float, ...] | None = None
    targets = [read(row) for row in rows]
    known = [index for index, target in enumerate(targets) if target is not None]
    if len(known) >= 200:
        doubt = np.asarray(
            [1 - max(target.values()) / sum(target.values()) for target in targets if target]
        )
        hidden = float(doubt.mean())
        ranked = np.asarray(known)[np.argsort(doubt, kind="stable")]
        quarters = tuple(float(wrong[part].mean()) for part in np.array_split(ranked, 4))

    groups: dict[str, Counter[str]] = {}
    for row in rows:
        groups.setdefault(row.normalized_input, Counter())[row.output] += 1
    repeated = [group for group in groups.values() if group.total() > 1]
    repeat_rows = sum(group.total() for group in repeated)
    conflict = (
        sum(group.total() - max(group.values()) for group in repeated) / repeat_rows
        if repeat_rows >= 50
        else None
    )

    held_out = round(calib_fraction * len(rows))
    need = minimum_zero_error_count(target_error, 1 - confidence)
    findings = label_warnings(counts)
    if held_out * max(coverage, 0.0) < need:
        findings.append(
            f"Too few rows to certify: about {held_out * coverage:,.0f} held-out requests would be "
            f"answered locally, and at least {need:,} are needed even with zero disagreements. "
            "Log more traffic or raise the budget."
        )
    balance = balance_warning([row.output for row in rows])
    if balance is not None:
        findings.append(balance)
    if quarters is not None and quarters[-1] > max(2 * quarters[0], 0.1):
        findings.append(
            f"Disagreement concentrates where your LLM is unsure ({quarters[-1]:.0%} against "
            f"{quarters[0]:.0%} where it is surest). Greedy decoding hides this; it does not "
            "remove it. Clearer label definitions, or merging labels that overlap, help more "
            "than further logs."
        )
    if conflict is not None and conflict > target_error:
        findings.append(
            f"Your LLM contradicts itself on {conflict:.1%} of repeated rows. Use temperature 0 "
            "with a fixed prompt."
        )
    if hidden is None:
        findings.append(
            "No label probabilities are logged. Return Answer(label, probabilities) from your "
            "teacher to train on them and to see where your LLM is unsure."
        )
    if encoder is None:
        findings.append(
            "Only word features were used. The embedding tier usually raises coverage: "
            'pip install "stepdown[embed]" and pass an embedding model.'
        )
    if not findings:
        findings.append("Nothing stands out. Compile this log.")
    return Diagnosis(
        len(rows),
        len(counts),
        target_error,
        disagreement,
        coverage,
        need,
        held_out,
        hidden,
        quarters,
        conflict,
        tuple(findings),
    )
