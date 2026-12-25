"""Sparse TF-IDF features and a small deterministic classifier."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from inspect import signature
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix
from scipy.special import logsumexp, softmax
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion

from ..config import EMBEDDING
from ..probabilities import read, training_targets
from ..store import Record
from .embedding import LocalEncoder

CONFIDENCE_FOLDS = 5
CONFIDENCE_SCALES = tuple(float(value) for value in np.geomspace(0.5, 8.0, 41))


def _inverse_penalty(value: float) -> dict[str, float]:
    """Name the L2 strength as this scikit-learn version expects (`C` became `alpha = 1 / C`)."""
    if "alpha" in signature(LogisticRegression.__init__).parameters:
        return {"alpha": 1 / value}
    return {"C": value}


def word_vectorizer(vocabulary: dict[str, int] | None = None) -> TfidfVectorizer:
    return TfidfVectorizer(
        tokenizer=str.split,
        token_pattern=None,
        lowercase=False,
        ngram_range=(1, 2),
        dtype=np.float64,
        vocabulary=vocabulary,
    )


def char_vectorizer(vocabulary: dict[str, int] | None = None) -> TfidfVectorizer:
    return TfidfVectorizer(
        analyzer="char",
        lowercase=False,
        ngram_range=(3, 5),
        vocabulary=vocabulary,
    )


@dataclass(frozen=True)
class ModelPrediction:
    """Model label, maximum probability, and label coverage."""

    label: str
    confidence: float
    covered: bool


@dataclass
class LocalModel:
    """A word TF-IDF model with optional character features.

    Example:
        `model = LocalModel.fit(train, seed=7, char_ngrams=True)`
    """

    vectorizer: Any
    classifier: Any
    labels: tuple[str, ...]
    label_counts: dict[str, int]
    k_min: int
    semantic_classifier: Any = None
    encoder: LocalEncoder | None = None

    @classmethod
    def fit(
        cls,
        records: Sequence[Record],
        seed: int,
        k_min: int = 5,
        char_ngrams: bool = False,
        encoder: LocalEncoder | None = None,
    ) -> "LocalModel | None":
        """Train on normalized records, e.g. `LocalModel.fit(train, seed=7)`.

        Rows that carry label probabilities train toward those probabilities. The
        result is then rescaled so that its confidence tracks agreement with the
        logged answers, which is what the thresholds are about.
        """
        model = cls._fit(records, seed, k_min, char_ngrams, encoder)
        if model is None or model.classifier is None or not any(map(read, records)):
            return model
        held = records[::CONFIDENCE_FOLDS]
        rest = [row for index, row in enumerate(records) if index % CONFIDENCE_FOLDS]
        probe = cls._fit(rest, seed, k_min, char_ngrams, encoder) if len(held) >= 100 else None
        if probe is None or probe.classifier is None:
            return model
        texts = [row.normalized_input for row in held]
        semantic = encoder.encode(texts) if encoder is not None else None
        scale = probe._agreement_scale(texts, semantic, [row.output for row in held])
        for classifier in (model.classifier, model.semantic_classifier):
            if classifier is not None:
                classifier.coef_ = classifier.coef_ * scale
                classifier.intercept_ = classifier.intercept_ * scale
        return model

    def _agreement_scale(
        self, texts: Sequence[str], semantic: Any, answers: Sequence[str]
    ) -> float:
        """Choose the logit scale that best predicts held-out answers."""
        column = {label: index for index, label in enumerate(self.labels)}
        kept = [index for index, answer in enumerate(answers) if answer in column]
        if not kept:
            return 1.0
        probabilities = self.predict_proba(self.transform(texts), semantic)[kept]
        logs = np.log(np.clip(probabilities, 1e-300, None))
        truth = np.asarray([column[answers[index]] for index in kept], dtype=np.intp)
        rows = np.arange(len(kept))

        def loss(scale: float) -> float:
            scaled = logs * scale
            return float(np.mean(logsumexp(scaled, axis=1) - scaled[rows, truth]))

        return float(min(CONFIDENCE_SCALES, key=loss))

    @classmethod
    def _fit(
        cls,
        records: Sequence[Record],
        seed: int,
        k_min: int = 5,
        char_ngrams: bool = False,
        encoder: LocalEncoder | None = None,
    ) -> "LocalModel | None":
        if k_min < 1:
            raise ValueError("k_min must be positive.")
        texts = [row.normalized_input for row in records]
        if not any(texts):
            return None
        outputs = [row.output for row in records]
        counts = Counter(outputs)
        word = word_vectorizer()
        vectorizer = word
        if char_ngrams and any(len(text) >= 3 for text in texts):
            vectorizer = FeatureUnion(
                [
                    ("word", word),
                    ("char", char_vectorizer()),
                ]
            )
        matrix = vectorizer.fit_transform(texts)
        classifier = None
        semantic_classifier = None
        labels = tuple(sorted(counts))
        if len(labels) > 1:
            targets = training_targets(records)
            weights = None
            rows: Any = slice(None)
            if targets is not None:
                rows, outputs, weights = targets
            classifier = LogisticRegression(
                solver="saga",
                max_iter=2000,
                tol=1e-3,
                random_state=seed % (2**32),
                **_inverse_penalty(10),
            )
            classifier.fit(matrix[rows], outputs, sample_weight=weights)
            if encoder is not None:
                semantic_classifier = LogisticRegression(
                    solver="lbfgs",
                    max_iter=1000,
                    tol=1e-3,
                    random_state=seed % (2**32),
                    **_inverse_penalty(EMBEDDING.head_c),
                )
                # Some BLAS builds raise floating-point flags on finite matmul results.
                # Check the actual fitted parameters before using them.
                with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
                    semantic_classifier.fit(
                        np.asarray(encoder.encode(texts))[rows], outputs, sample_weight=weights
                    )
                if not (
                    np.isfinite(semantic_classifier.coef_).all()
                    and np.isfinite(semantic_classifier.intercept_).all()
                ):
                    raise ValueError("The fitted semantic classifier has non-finite parameters.")
        return cls(
            vectorizer, classifier, labels, dict(counts), k_min, semantic_classifier, encoder
        )

    def transform(self, texts: Sequence[str]) -> Any:
        """Transform normalized texts into CSR features, e.g. `model.transform(["refund"])`."""
        return csr_matrix(self.vectorizer.transform(texts))

    def predict_proba(
        self, matrix: Any, semantic: Any = None
    ) -> np.ndarray[Any, np.dtype[np.float64]]:
        """Return probabilities in label order, e.g. `model.predict_proba(features)`."""
        if self.classifier is None:
            return np.ones((matrix.shape[0], 1))
        lexical = np.asarray(self.classifier.predict_proba(matrix), dtype=np.float64)
        if self.semantic_classifier is None:
            return lexical
        if semantic is None:
            raise ValueError("Semantic features are required by the fitted embedding tier.")
        with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
            dense = np.asarray(self.semantic_classifier.predict_proba(semantic), dtype=np.float64)
        if not np.isfinite(dense).all():
            raise ValueError("The semantic classifier returned non-finite probabilities.")
        floor = EMBEDDING.probability_floor
        mixed = np.log(np.clip(dense, floor, 1.0)) + EMBEDDING.lexical_weight * np.log(
            np.clip(lexical, floor, 1.0)
        )
        return np.asarray(softmax(mixed, axis=1), dtype=np.float64)

    def predict(self, matrix: Any, semantic: Any = None) -> list[ModelPrediction]:
        """Return top labels and coverage, e.g. `model.predict(features)`."""
        probabilities = self.predict_proba(matrix, semantic)
        predictions = []
        for index in range(probabilities.shape[0]):
            column = int(probabilities[index].argmax())
            label = self.labels[column]
            predictions.append(
                ModelPrediction(
                    label,
                    float(probabilities[index, column]),
                    self.label_counts[label] >= self.k_min,
                )
            )
        return predictions
