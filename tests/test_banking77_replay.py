"""Stable-order, 50-seed local regression with cached Banking77 and BGE assets."""

import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from statistics import mean

import pytest
from test_banking77_local import _hold_out_classes, banking77_pairs  # noqa: F401

from stepdown import Record, compile_step
from stepdown.artifact import _digest
from stepdown.calibrate import candidate_sequence, fixed_sequence
from stepdown.compiler import _TrainingPlans
from stepdown.config import BGE_CHECKSUMS
from stepdown.gate import ScoredPrediction, Thresholds
from stepdown.normalize import normalize
from stepdown.tiers.embedding import LocalEncoder


def _ranked_rows(size, counts):
    # The compiler's two-band policies are nested. The count differences
    # reconstruct exactly the same admissions and errors for every cutoff.
    rows = []
    previous_accepts = previous_errors = 0
    for confidence, accepts, errors in counts:
        score = ScoredPrediction("match", confidence, True, 1.0, True)
        new_errors = errors - previous_errors
        new_matches = accepts - previous_accepts - new_errors
        rows.extend([(score, "mismatch")] * new_errors)
        rows.extend([(score, "match")] * new_matches)
        previous_accepts, previous_errors = accepts, errors
    return rows + [(None, "match")] * (size - previous_accepts)


def test_cached_banking77_start_regression():
    """Replay all 50 starts in normal CI using counts from the pinned fixture."""
    data = json.loads((Path(__file__).parent / "fixtures" / "banking77_b1_counts.json").read_text())
    assert data["schema_version"] == 1
    assert len(data["seeds"]) == 50
    tight_coverage, test_coverage = [], []
    for seed, (n_train, n_cert, n_test, tiers) in enumerate(data["seeds"]):
        train = _ranked_rows(n_train, [(c, n, e) for c, n, e, _, _, _ in tiers])
        cert = _ranked_rows(n_cert, [(c, n, e) for c, _, _, n, e, _ in tiers])
        candidates = tuple(Thresholds(c, 0.35) for c, *_ in tiers)
        test_counts = {row[0]: row[-1] for row in tiers}
        measured = []
        for epsilon in (0.01, 0.03):
            sequence = candidate_sequence(
                train,
                n_cert,
                epsilon,
                0.05,
                semantic=True,
                max_power_start=True,
                learned_candidates=candidates,
                anchor_epsilon=0.01,
                prefer_expected_coverage=True,
            )
            selected = fixed_sequence(sequence, cert, epsilon, 0.05, prefer_coverage=True)
            measured.append(
                (
                    selected.passing.accepted / n_cert,
                    test_counts[selected.thresholds.confidence] / n_test,
                )
                if selected.passing is not None and selected.thresholds is not None
                else (0, 0)
            )
        tight, loose = measured
        assert all(a <= b for a, b in zip(tight, loose)), seed
        tight_coverage.append(tight[0])
        test_coverage.append(tight[1])
    assert tight_coverage.count(0) <= 4
    assert mean(tight_coverage) >= 0.50
    assert mean(test_coverage) >= 0.50


def _initialize(train, test, model_dir, cache):
    global _train, _test, _encoder, _train_vectors, _test_vectors
    _train, _test = train, test
    _encoder = LocalEncoder(model_dir, cache=cache)
    _encoder.prepare([normalize(text) for text, _ in train])
    _train_vectors = _encoder._cache
    _encoder.prepare([normalize(text) for text, _ in test])
    _test_vectors = _encoder._cache


def _paired_coverage(train, test, seed):
    rows = [Record(text, label) for text, label in train]
    plans = _TrainingPlans()
    measured = []
    for epsilon in (0.01, 0.03):
        _encoder._cache = _train_vectors
        policy = compile_step(
            "banking77-replay",
            rows,
            seed=seed,
            target_error=epsilon,
            shadow_rate=0,
            _prepared_encoder=_encoder,
            _training_plans=plans,
        )
        _encoder._cache = _test_vectors
        texts = [normalize(text) for text, _ in test]
        accepted = sum(
            result[0] is not None
            for i in range(0, len(texts), 256)
            for result in policy._cheap_many(texts[i : i + 256])
        )
        measured.append((policy.report.coverage, accepted / len(test)))
    return measured


def _replay_seed(seed):
    iid = _paired_coverage(_train, _test, seed)
    known, unseen = _hold_out_classes(_train, _test, seed)
    guard = _paired_coverage(known, unseen, seed)
    return seed, iid, guard


def test_banking77_stable_order_50_seed_replay(banking77_pairs):  # noqa: F811
    cache = os.environ.get("STEPDOWN_BANKING77_REPLAY_CACHE")
    model = os.environ.get("STEPDOWN_BANKING77_EMBEDDING_DIR")
    if not cache or not model:
        pytest.skip("Set the local Banking77 replay cache and pinned embedding directory.")
    manifest = Path(__file__).parents[1] / "benchmarks" / "datasets" / "sources.json"
    fixture = Path(os.environ["STEPDOWN_BANKING77_DIR"])
    for pin in json.loads(manifest.read_text()):
        if pin["dataset"] == "banking77":
            assert _digest(fixture / pin["filename"]) == pin["sha256"]
    for name, checksum in BGE_CHECKSUMS.items():
        assert _digest(Path(model) / name) == checksum
    train, test = banking77_pairs
    test_keys = {normalize(text) for text, _ in test}
    train = [row for row in train if normalize(row[0]) not in test_keys]
    # Keep this order fixed. The compiler seed is the only IID split variable.
    Random(0).shuffle(train)
    Random(1).shuffle(test)
    workers = int(os.environ.get("STEPDOWN_BANKING77_REPLAY_WORKERS", "4"))
    with ProcessPoolExecutor(
        max_workers=workers, initializer=_initialize, initargs=(train, test, model, cache)
    ) as pool:
        results = list(pool.map(_replay_seed, range(50)))

    zeros = [seed for seed, (tight, _), _ in results if tight[0] == 0]
    cert_mean = mean(tight[0] for _, (tight, _), _ in results)
    test_mean = mean(tight[1] for _, (tight, _), _ in results)
    inversions = [
        seed for seed, (tight, loose), _ in results if any(a > b for a, b in zip(tight, loose))
    ]
    unseen_min = 1 - max(coverage for _, _, guard in results for _, coverage in guard)
    print(
        json.dumps(
            {
                "seeds": results,
                "zeros": zeros,
                "cert_mean": cert_mean,
                "test_mean": test_mean,
                "inversions": inversions,
                "min_unseen_fallback": unseen_min,
            }
        )
    )
    assert len(zeros) <= 4, zeros
    assert cert_mean >= 0.50 and test_mean >= 0.50, (cert_mean, test_mean)
    assert not inversions, inversions
    assert unseen_min >= 0.95, unseen_min
