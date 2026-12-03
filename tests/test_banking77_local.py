"""Opt-in regression using local Banking77 CSVs. This test never downloads data."""

import csv
import os
from math import ceil
from pathlib import Path
from random import Random

import pytest

from stepdown import compile_step, evaluate


def _hold_out_classes(train, test, seed):
    labels = sorted({label for _, label in train + test})
    Random(seed + 100).shuffle(labels)
    unseen = set(labels[: ceil(len(labels) * 0.2)])
    known = [pair for pair in train if pair[1] not in unseen]
    Random(seed).shuffle(known)
    return known, [pair for pair in test if pair[1] in unseen]


@pytest.fixture(scope="module")
def banking77_pairs():
    cache = os.environ.get("STEPDOWN_BANKING77_DIR")
    if not cache:
        pytest.skip("Set STEPDOWN_BANKING77_DIR to the cached Banking77 directory.")

    def read(split):
        with (Path(cache) / f"{split}.csv").open(encoding="utf-8", newline="") as stream:
            return [(row["text"], row["category"]) for row in csv.DictReader(stream)]

    train, test = read("train"), read("test")
    assert len(train) == 10_003 and len(test) == 3_080
    return train, test


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_banking77_certified_coverage(banking77_pairs, seed):
    train, test = banking77_pairs
    compiled = compile_step("banking77", train, target_error=0.03, shadow_rate=0, seed=seed)
    metrics = evaluate(compiled, test, cost_teacher=0)
    bound = compiled.report.tiers["cheap"].upper_bound
    assert bound is not None and bound <= 0.03
    assert metrics.coverage > 0.40, compiled.report.to_markdown()
    assert metrics.cheap_path_disagreement is not None and metrics.cheap_path_disagreement <= 0.03


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_banking77_three_thousand_row_certification(banking77_pairs, seed):
    encoder = os.environ.get("STEPDOWN_BANKING77_EMBEDDING_DIR")
    if not encoder:
        pytest.skip("Set STEPDOWN_BANKING77_EMBEDDING_DIR to the local BGE ONNX directory.")
    train, test = banking77_pairs
    train = train.copy()
    Random(0).shuffle(train)
    logged = train[:3000]
    tight = compile_step(
        "banking77-3000",
        logged,
        target_error=0.01,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    policy = compile_step(
        "banking77-3000",
        logged,
        target_error=0.03,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    assert policy.report.coverage >= 0.50, policy.report.to_markdown()
    assert policy.report.coverage >= tight.report.coverage
    assert policy.report.tiers["cheap"].upper_bound <= 0.03
    known, held = _hold_out_classes(logged, test, seed)
    policy = compile_step(
        "banking77-3000-unseen",
        known,
        target_error=0.03,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    assert evaluate(policy, held, cost_teacher=0).coverage <= 0.05, policy.report.to_markdown()


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_banking77_embedding_coverage_and_unseen_fallback(banking77_pairs, seed, tmp_path):
    from stepdown import load
    from stepdown.artifact import read_manifest
    from stepdown.normalize import normalize

    encoder = os.environ.get("STEPDOWN_BANKING77_EMBEDDING_DIR")
    if not encoder:
        pytest.skip("Set STEPDOWN_BANKING77_EMBEDDING_DIR to the local BGE ONNX directory.")
    train, test = banking77_pairs
    # Match the benchmark runner's deduplication, shuffling and class holdout.
    test_keys = {normalize(text) for text, _ in test}
    train = [pair for pair in train if normalize(pair[0]) not in test_keys]
    Random(0).shuffle(train)
    Random(1).shuffle(test)
    iid_train = train.copy()
    Random(seed).shuffle(iid_train)
    policy = compile_step(
        "banking77-iid",
        iid_train,
        target_error=0.01,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    metrics = evaluate(policy, test, cost_teacher=0)
    bound = policy.report.tiers["cheap"].upper_bound
    assert bound is not None and bound <= 0.01
    assert metrics.coverage >= 0.50, policy.report.to_markdown()
    assert metrics.cheap_path_disagreement is not None and metrics.cheap_path_disagreement <= 0.01
    looser = compile_step(
        "banking77-iid",
        iid_train,
        target_error=0.03,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    assert looser.report.coverage >= policy.report.coverage
    assert evaluate(looser, test, cost_teacher=0).coverage >= metrics.coverage

    if seed == 0:
        artifact = tmp_path / "bge"
        looser.save(artifact)
        assert read_manifest(artifact)["format_version"] == 3
        restored = load(artifact)
        assert restored.report.thresholds == looser.report.thresholds
        cheap_text = next(text for text, _ in test if looser._cheap(normalize(text))[0] is not None)
        assert restored(cheap_text) == looser(cheap_text)

    known_train, held_out = _hold_out_classes(train, test, seed)
    policy = compile_step(
        "banking77-unseen",
        known_train,
        target_error=0.03,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    stress = evaluate(policy, held_out, cost_teacher=0)
    assert stress.coverage <= 0.05, policy.report.to_markdown()
