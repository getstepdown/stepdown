"""Store library-defined model heads as JSON metadata and numeric arrays."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion

from .errors import ArtifactVersionError
from .tiers.model import LocalModel, char_vectorizer, word_vectorizer


def save_model(model: LocalModel | None, directory: Path) -> None:
    """Write only library-defined model state and scalar metadata."""
    state: dict[str, Any] = {"enabled": model is not None}
    arrays = {}
    if model is not None:
        transformers = (
            model.vectorizer.transformer_list
            if isinstance(model.vectorizer, FeatureUnion)
            else [("word", model.vectorizer)]
        )
        state.update(
            labels=model.labels,
            counts=model.label_counts,
            k_min=model.k_min,
            vocabulary={name: vectorizer.vocabulary_ for name, vectorizer in transformers},
            semantic=model.semantic_classifier is not None,
        )
        for name, vectorizer in transformers:
            arrays[f"{name}_idf"] = vectorizer.idf_
        for name, classifier in (
            ("lexical", model.classifier),
            ("semantic", model.semantic_classifier),
        ):
            if classifier is not None:
                arrays[f"{name}_coef"] = classifier.coef_
                arrays[f"{name}_intercept"] = classifier.intercept_
    (directory / "model.json").write_text(
        json.dumps(state, ensure_ascii=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    np.savez_compressed(directory / "model.npz", **arrays)


def _numeric(data: Any, name: str) -> np.ndarray[Any, Any]:
    array: np.ndarray[Any, Any] = data[name]
    if array.dtype.kind != "f" or not np.isfinite(array).all():
        raise ArtifactVersionError(f"Model array {name} must contain finite floating-point values.")
    return array


def _read_vocabulary(data: object) -> dict[str, int]:
    if (
        not isinstance(data, dict)
        or not data
        or any(not isinstance(word, str) or type(index) is not int for word, index in data.items())
        or set(data.values()) != set(range(len(data)))
    ):
        raise ArtifactVersionError("Model vocabulary indices must be unique and consecutive.")
    return data


def _classifier(
    data: Any,
    name: str,
    labels: list[str],
    width: int | None,
) -> Any:
    coefficients = _numeric(data, f"{name}_coef")
    intercept = _numeric(data, f"{name}_intercept")
    height = 1 if len(labels) == 2 else len(labels)
    if (
        coefficients.ndim != 2
        or coefficients.shape[0] != height
        or coefficients.shape[1] < 1
        or (width is not None and coefficients.shape[1] != width)
        or intercept.shape != (height,)
    ):
        raise ArtifactVersionError(f"Invalid {name} classifier array dimensions.")
    classifier = LogisticRegression(solver="saga" if name == "lexical" else "lbfgs")
    classifier.classes_ = np.asarray(labels)
    classifier.coef_ = coefficients
    classifier.intercept_ = intercept
    classifier.n_features_in_ = coefficients.shape[1]
    return classifier


def read_model(directory: Path) -> LocalModel | None:
    """Read version 2 model state without opening any executable serialization format."""
    metadata = directory / "model.json"
    if metadata.stat().st_size > 64 << 20:
        raise ArtifactVersionError("Model metadata exceeds 64 MiB.")
    state = json.loads(metadata.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or type(state.get("enabled")) is not bool:
        raise ArtifactVersionError("Invalid model metadata.")
    if not state["enabled"]:
        return None
    labels = state["labels"]
    counts = state["counts"]
    k_min = state["k_min"]
    vocabulary = state["vocabulary"]
    semantic = state["semantic"]
    if (
        not isinstance(labels, list)
        or not labels
        or not all(isinstance(x, str) for x in labels)
        or sorted(set(labels)) != labels
        or not isinstance(counts, dict)
        or counts.keys() != set(labels)
        or any(type(n) is not int or n < 1 for n in counts.values())
        or type(k_min) is not int
        or k_min < 1
        or type(semantic) is not bool
        or not isinstance(vocabulary, dict)
        or set(vocabulary) not in ({"word"}, {"word", "char"})
        or semantic
        and len(labels) < 2
    ):
        raise ArtifactVersionError("Invalid model labels, counts or features.")
    with np.load(directory / "model.npz", allow_pickle=False) as data:
        transformers = []
        width = 0
        for name, initialize in (("word", word_vectorizer), ("char", char_vectorizer)):
            if name not in vocabulary:
                continue
            lookup = _read_vocabulary(vocabulary[name])
            idf = _numeric(data, f"{name}_idf")
            if idf.shape != (len(lookup),) or np.any(idf <= 0):
                raise ArtifactVersionError(f"Invalid {name} feature weights.")
            vectorizer = initialize(lookup)
            vectorizer.idf_ = idf
            transformers.append((name, vectorizer))
            width += len(lookup)
        features = FeatureUnion(transformers) if len(transformers) > 1 else transformers[0][1]
        lexical = _classifier(data, "lexical", labels, width) if len(labels) > 1 else None
        dense = _classifier(data, "semantic", labels, None) if semantic else None
    return LocalModel(features, lexical, tuple(labels), counts, k_min, dense)
