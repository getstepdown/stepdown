"""Opt-in CLINC150 regression using local assets only."""

import hashlib
import json
import os
from math import ceil
from pathlib import Path
from random import Random

import pytest

from stepdown import compile_step, evaluate
from stepdown.normalize import normalize

_CLINC_SHA256 = "36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"


@pytest.fixture(scope="module")
def clinc150():
    cached = os.environ.get("STEPDOWN_CLINC150_FILE")
    encoder = os.environ.get("STEPDOWN_CLINC150_EMBEDDING_DIR")
    if not cached or not encoder:
        pytest.skip(
            "Set STEPDOWN_CLINC150_FILE and STEPDOWN_CLINC150_EMBEDDING_DIR to local assets."
        )
    raw = Path(cached).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == _CLINC_SHA256, "Use the pinned CLINC150 fixture."
    corpus = json.loads(raw)
    test, out_of_scope = corpus["test"], corpus["oos_test"]
    external_keys = {normalize(text) for text, _ in test + out_of_scope}
    train = [pair for pair in corpus["train"] if normalize(pair[0]) not in external_keys]
    Random(0).shuffle(train)
    return encoder, train, test, out_of_scope


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def test_clinc150_coverage_and_unseen_fallback(clinc150, seed):
    encoder, train, test, out_of_scope = clinc150
    iid = train.copy()
    Random(seed).shuffle(iid)
    policy = compile_step(
        "clinc150-iid",
        iid,
        target_error=0.01,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    metrics = evaluate(policy, test, cost_teacher=0)
    assert policy.report.tiers["cheap"].upper_bound <= 0.01
    assert metrics.coverage >= 0.45, policy.report.to_markdown()
    assert evaluate(policy, out_of_scope, cost_teacher=0).coverage <= 0.05
    if seed < 3:
        looser = compile_step(
            "clinc150-iid",
            iid,
            target_error=0.03,
            seed=seed,
            shadow_rate=0,
            embedding_model=encoder,
        )
        assert looser.report.tiers["cheap"].upper_bound <= 0.03
        assert looser.report.coverage >= policy.report.coverage
        assert evaluate(looser, test, cost_teacher=0).coverage >= metrics.coverage

    labels = sorted({label for _, label in train})
    Random(seed + 100).shuffle(labels)
    unknown = set(labels[: ceil(len(labels) * 0.2)])
    known = [pair for pair in train if pair[1] not in unknown]
    Random(seed).shuffle(known)
    held = [pair for pair in test if pair[1] in unknown]
    policy = compile_step(
        "clinc150-unseen",
        known,
        target_error=0.03,
        seed=seed,
        shadow_rate=0,
        embedding_model=encoder,
    )
    assert evaluate(policy, held, cost_teacher=0).coverage <= 0.05, policy.report.to_markdown()
