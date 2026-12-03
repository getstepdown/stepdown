"""Explicitly selected laptop benchmarks with no network access."""

import csv
import os
from pathlib import Path
from statistics import median
from time import perf_counter

import pytest

from stepdown import load
from stepdown.tiers.embedding import LocalEncoder

pytestmark = pytest.mark.slow


def test_local_route_throughput():
    artifact = os.environ.get("STEPDOWN_PERF_ARTIFACT")
    fixture = os.environ.get("STEPDOWN_BANKING77_DIR")
    if not artifact or not fixture:
        pytest.skip("Set STEPDOWN_PERF_ARTIFACT and STEPDOWN_BANKING77_DIR to local assets.")
    policy = load(artifact, fallback=lambda _: "fallback")
    with (Path(fixture) / "test.csv").open(encoding="utf-8", newline="") as stream:
        texts = [row["text"] for row in csv.DictReader(stream)][:256]
    policy.route(texts[0])
    start = perf_counter()
    scalar = [policy.route(text) for text in texts]
    scalar_elapsed = perf_counter() - start
    start = perf_counter()
    batch = policy.route_batch(texts)
    batch_elapsed = perf_counter() - start
    print(
        f"route p50 {median(route.latency_ms for route in scalar):.3f} ms, "
        f"batch speedup {scalar_elapsed / batch_elapsed:.2f}×"
    )
    assert [(route.answer, route.tier) for route in batch] == [
        (route.answer, route.tier) for route in scalar
    ]


def test_encoder_cache_latency(tmp_path):
    assets = os.environ.get("STEPDOWN_BANKING77_EMBEDDING_DIR")
    fixture = os.environ.get("STEPDOWN_BANKING77_DIR")
    if not assets or not fixture:
        pytest.skip("Set STEPDOWN_BANKING77_EMBEDDING_DIR and STEPDOWN_BANKING77_DIR.")
    with (Path(fixture) / "train.csv").open(encoding="utf-8", newline="") as stream:
        texts = [row["text"] for row in csv.DictReader(stream)][:1024]
    encoder = LocalEncoder(assets, cache=tmp_path)
    start = perf_counter()
    encoder.prepare(texts)
    cold = perf_counter() - start
    original = encoder.encode(texts)
    encoder.finish()
    start = perf_counter()
    encoder.prepare(texts)
    warm = perf_counter() - start
    print(f"encode cold {cold:.3f} s, warm {warm:.3f} s")
    assert (encoder.encode(texts) == original).all()
