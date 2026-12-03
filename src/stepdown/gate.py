"""Cosine novelty scores and conformal familiarity checks."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np
from sklearn.neighbors import NearestNeighbors

from .config import EMBEDDING
from .store import Record
from .tiers.model import LocalModel, ModelPrediction
from .tiers.rules import CodeTier


@dataclass(frozen=True)
class Thresholds:
    """A confidence and novelty cutoff with optional high-confidence credit."""

    confidence: float
    novelty_p: float
    credit_confidence: float = EMBEDDING.confidence_credit_min
    credit_novelty_p: float | None = None

    def to_dict(self) -> dict[str, float]:
        """Store the extra cutoffs only for policies that use them."""
        values = {"confidence": self.confidence, "novelty_p": self.novelty_p}
        if self.credit_novelty_p is not None:
            values.update(
                credit_confidence=self.credit_confidence, credit_novelty_p=self.credit_novelty_p
            )
        return values


@dataclass(frozen=True)
class ScoredPrediction:
    """A model prediction annotated with its novelty evidence."""

    label: str
    confidence: float
    covered: bool
    novelty_p: float
    supported: bool
    familiar: bool = True

    def rejection(self, thresholds: Thresholds) -> str | None:
        """Return the first failed gate condition, or None for an accepted prediction."""
        if not self.covered:
            return "label_underrepresented"
        if not self.supported:
            return "no_neighbor_overlap"
        novelty_p = thresholds.novelty_p
        if (
            thresholds.credit_novelty_p is not None
            and self.confidence >= thresholds.credit_confidence
        ):
            novelty_p = thresholds.credit_novelty_p
        if not self.familiar or self.novelty_p < novelty_p:
            return "novel_input"
        if self.confidence < thresholds.confidence:
            return "low_confidence"
        return None


@dataclass
class NoveltyGate:
    """Mean k-nearest cosine distance ranked against calibrated reference distances."""

    reference: Any
    calibration: np.ndarray[Any, np.dtype[np.float64]]
    k: int = 5
    reference_labels: tuple[str, ...] = ()
    normalize_by_class: bool = False
    _neighbors: dict[str | None, Any] = field(init=False, repr=False)
    _distance_scales: dict[str, float] = field(init=False, repr=False)
    training_reference: np.ndarray[Any, np.dtype[np.float64]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.k < 1 or self.reference.shape[0] < 1:
            raise ValueError("Novelty needs at least one reference vector and a positive k.")
        self.calibration = np.sort(np.asarray(self.calibration, dtype=np.float64))
        self._neighbors = {}
        if self.reference_labels:
            labels = np.asarray(self.reference_labels)
            if len(labels) != self.reference.shape[0]:
                raise ValueError("Novelty reference vectors must align with their labels.")
            for label in sorted(set(self.reference_labels)):
                self._neighbors[label] = self._fit_neighbors(self.reference[labels == label])
        else:
            self._neighbors[None] = self._fit_neighbors(self.reference)
        self._distance_scales = {}
        ranks: list[float] = []
        if self.normalize_by_class:
            for neighbor_label, index in self._neighbors.items():
                if neighbor_label is None or index.n_samples_fit_ < 2:
                    continue
                # With no queries supplied, sklearn excludes each example itself.
                count = min(self.k, index.n_samples_fit_ - 1)
                distances = index.kneighbors(n_neighbors=count, return_distance=True)[0].mean(1)
                radius = max(0.02, float(np.quantile(distances, 0.75)))
                scale = (0.15 / radius) ** 0.5
                self._distance_scales[neighbor_label] = scale
                ranks.extend(np.clip(distances * scale, 0, 1 - 1e-9).tolist())
        self.training_reference = np.sort(np.asarray(ranks, dtype=np.float64))

    def _fit_neighbors(self, matrix: Any) -> Any:
        return NearestNeighbors(metric="cosine", algorithm="brute").fit(matrix)

    @classmethod
    def fit(
        cls, model: LocalModel, train: Sequence[Record], k: int, *, normalize_by_class: bool = False
    ) -> NoveltyGate:
        """Build a reference from the fitted model's training requests."""
        empty = np.array([], dtype=np.float64)
        if model.encoder is None:
            texts = list(dict.fromkeys(row.normalized_input for row in train))
            return cls(model.transform(texts), empty, k)
        examples = list(dict.fromkeys((row.normalized_input, row.output) for row in train))
        semantic_texts, labels = zip(*examples, strict=True)
        return cls(
            model.encoder.encode(semantic_texts),
            empty,
            min(k, EMBEDDING.neighbors),
            labels,
            normalize_by_class,
        )

    def distances(
        self, matrix: Any, predictions: Sequence[ModelPrediction] = ()
    ) -> np.ndarray[Any, np.dtype[np.float64]]:
        """Score cosine distances globally or within the predicted semantic label."""
        scores = np.ones(matrix.shape[0], dtype=np.float64)
        groups: dict[str | None, list[int]] = {}
        if self.reference_labels:
            if len(predictions) != matrix.shape[0]:
                raise ValueError("Semantic novelty requires one predicted label per request.")
            for index, prediction in enumerate(predictions):
                groups.setdefault(prediction.label, []).append(index)
        else:
            groups[None] = list(range(matrix.shape[0]))
        for label, indices in groups.items():
            index = self._neighbors[label]
            n_neighbors = min(self.k, index.n_samples_fit_)
            for start in range(0, len(indices), 128):
                batch = indices[start : start + 128]
                with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
                    distances = index.kneighbors(
                        matrix[batch], n_neighbors=n_neighbors, return_distance=True
                    )[0]
                values = np.mean(distances, axis=1)
                scale = self._distance_scales.get(label, 1.0) if label is not None else 1.0
                if scale != 1.0:
                    values = np.where(
                        values >= 1 - 1e-12, values, np.minimum(values * scale, 1 - 1e-9)
                    )
                scores[batch] = values
        if not np.isfinite(scores).all():
            raise ValueError("Novelty scoring returned non-finite distances.")
        return np.clip(scores, 0.0, 1.0)

    def signals(
        self, model: LocalModel, texts: Sequence[str]
    ) -> tuple[list[ModelPrediction], np.ndarray[Any, np.dtype[np.float64]]]:
        """Predict labels and measure novelty using the same features as deployment."""
        matrix = model.transform(texts)
        semantic = model.encoder.encode(texts) if model.encoder is not None else None
        predictions = model.predict(matrix, semantic)
        return predictions, self.distances(matrix if semantic is None else semantic, predictions)

    def score(self, prediction: ModelPrediction, distance: float) -> ScoredPrediction:
        """Rank distance against held-out distances, retaining ties conservatively."""
        return score_prediction(prediction, distance, self.calibration)

    def filter_rules(
        self, model: LocalModel, code: CodeTier, texts: Sequence[str], thresholds: Thresholds
    ) -> list[tuple[str, str] | None]:
        """Keep exact hits and familiarity-checked rules, using the rule's label.

        A phrase can propose a different label from the classifier. Its distance
        must therefore be measured against that proposed label's neighbors.
        The classifier must support the proposed label and pass its confidence
        and novelty cutoffs. Phrase precision alone cannot establish familiarity.
        """
        answers = [code.predict(text) for text in texts]
        indices = [i for i, answer in enumerate(answers) if answer and answer[1] == "rule"]
        if not indices:
            return answers
        queries = [texts[i] for i in indices]
        matrix = model.transform(queries)
        semantic = model.encoder.encode(queries) if model.encoder is not None else None
        model_predictions = model.predict(matrix, semantic)
        predictions = [
            ModelPrediction(
                answer[0],
                prediction.confidence,
                prediction.covered and answer[0] == prediction.label,
            )
            for i, prediction in zip(indices, model_predictions, strict=True)
            if (answer := answers[i]) is not None
        ]
        matrix = matrix if semantic is None else semantic
        distances = self.distances(matrix, predictions)
        for i, prediction, distance in zip(indices, predictions, distances, strict=True):
            if self.score(prediction, float(distance)).rejection(thresholds) is not None:
                answers[i] = None
        return answers


def require_rule_familiarity(
    score: ScoredPrediction, code: CodeTier, text: str, thresholds: Thresholds | None
) -> ScoredPrediction:
    """Apply the rule familiarity floor to every model proposal.

    The model may correct a rule's label. It must still establish familiarity
    against its own proposed label, without regaining high-confidence credit
    that the rule gate deliberately withheld. This fixed restriction is also
    applied before the model's independent certification and training planning.
    """
    if thresholds is not None and score.novelty_p < thresholds.novelty_p:
        return replace(score, familiar=False)
    return score


def score_prediction(
    prediction: ModelPrediction,
    distance: float,
    calibration: np.ndarray[Any, np.dtype[np.float64]],
) -> ScoredPrediction:
    """Attach novelty evidence using a sorted reference, e.g. `gate.score(pred, distance)`."""
    rank = int(np.searchsorted(calibration, distance, side="left"))
    p_value = (len(calibration) - rank + 1) / (len(calibration) + 1)
    return ScoredPrediction(
        prediction.label,
        prediction.confidence,
        prediction.covered,
        p_value,
        distance < 1 - 1e-12,
    )
