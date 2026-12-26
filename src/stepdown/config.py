"""Defaults for the embedding model and its threshold planning."""

from dataclasses import dataclass

# README's pinned BAAI/bge-small-en-v1.5 ONNX bundle.
BGE_CHECKSUMS = {
    "model.onnx": "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
}


# Files are fetched from this revision only, and checked against BGE_CHECKSUMS.
BGE_NAME = "bge-small"
_BGE_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
_BGE_ROOT = f"https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/{_BGE_REVISION}"
BGE_URLS = {
    "model.onnx": f"{_BGE_ROOT}/onnx/model.onnx",
    "tokenizer.json": f"{_BGE_ROOT}/tokenizer.json",
}


@dataclass(frozen=True)
class EmbeddingConfig:
    """Embedding heuristics fixed before per-request certification."""

    # Round 1 Banking77 development sweep. CLINC150 later supported keeping
    # the lexical term and showed a broad plateau around this regularization.
    lexical_weight: float = 0.7
    head_c: float = 100.0
    probability_floor: float = 1e-14
    # Round 1 Banking77 stress-test floor, also used when a log has too few
    # classes for a meaningful class-holdout experiment.
    novelty_floor: float = 0.35
    # Extra Round 1 thresholds resolved the high end of the blended confidence
    # scale where low-error configurations concentrate.
    high_confidences: tuple[float, ...] = (0.9999, 0.9995, 0.999, 0.998, 0.997, 0.992, 0.99)
    neighbors: int = 3
    # Five class-disjoint trials. The within-fold reference is separate from
    # both fitting and the unknown-label observations. The Round 2 3k-row
    # replay found these trials too pessimistic at about 27 rows per class.
    class_folds: int = 5
    class_holdout_rows_per_label: int = 50
    known_reference_fraction: float = 0.2
    unknown_rate: float = 0.05
    worst_fold_unknown_rate: float = 0.06
    # Keep the class-holdout guard independent of the disagreement budget.
    broad_unknown_margin: float = 0.03
    high_confidence_unknown_margin: float = 0.01
    # When policies retain both confidence bands, the held-class CLINC150
    # replay needed this minimum for the high-confidence path.
    credit_novelty_floor: float = 0.40
    # Dense gates normalize distances within each class. The combined
    # class-holdout screen covers both bands before request certification.
    normalized_credit_novelty_floor: float = 0.375
    normalized_combined_unknown_margin: float = 0.02
    normalized_min_confidence: float = 0.90
    broad_novelty_floor: float = 0.40
    confidence_credit_min: float = 0.99
    # With too few rows for class folds, hold the 0.40 floor below 0.925
    # confidence. Round 2 replayed both iid and held-class 3k Banking77.
    sparse_confidence_credit_min: float = 0.925
    # Keep the low-risk starting sequence available at looser error budgets.
    planning_target_error: float = 0.01


EMBEDDING = EmbeddingConfig()
