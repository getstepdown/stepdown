"""Guard certified operating points against performance-only changes."""

import json
from pathlib import Path

from conftest import model_rows

from stepdown import compile_step
from stepdown.compiler import _TrainingPlans


def _certification(report):
    return {
        "thresholds": report.thresholds,
        "coverage": report.coverage,
        "tiers": {name: tier.to_dict() for name, tier in report.tiers.items()},
    }


def test_certification_golden_and_reused_training_scores(monkeypatch):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    rows = list(model_rows())
    cache = _TrainingPlans()
    expected = json.loads((Path(__file__).parent / "fixtures/certification_v1.json").read_text())
    for epsilon in (0.12, 0.16):
        baseline = compile_step("golden", rows, target_error=epsilon, seed=7, shadow_rate=0)
        candidate = compile_step(
            "golden",
            rows,
            target_error=epsilon,
            seed=7,
            shadow_rate=0,
            _training_plans=cache,
        )
        assert _certification(candidate.report) == _certification(baseline.report)
        assert _certification(candidate.report) == expected[str(epsilon)]
    assert len(cache.requests) == 1


def test_banking77_certification_golden():
    """Recompile six pinned operating points locally using cached data and assets.

    This gate stays offline and opt-in. The synthetic golden above and the
    cached B1 count replay run in ordinary CI. Banking77's code screen rejected
    rules on all six baseline policies, so every certification bit must match.
    """
    import csv
    import os
    from collections import Counter
    from random import Random

    import pytest

    from stepdown import Record
    from stepdown.artifact import _digest
    from stepdown.config import BGE_CHECKSUMS
    from stepdown.normalize import normalize
    from stepdown.tiers.embedding import LocalEncoder

    cache = os.environ.get("STEPDOWN_BANKING77_GOLDEN_CACHE")
    model = os.environ.get("STEPDOWN_BANKING77_EMBEDDING_DIR")
    data = os.environ.get("STEPDOWN_BANKING77_DIR")
    if not cache or not model or not data:
        pytest.skip("Set local Banking77 data, embedding directory and golden cache.")
    fixture = json.loads(
        (Path(__file__).parent / "fixtures/banking77_certification_dc2acf0.json").read_text()
    )
    for filename, checksum in fixture["dataset_sha256"].items():
        assert _digest(Path(data) / filename) == checksum
    for filename, checksum in BGE_CHECKSUMS.items():
        assert _digest(Path(model) / filename) == checksum

    def read(split):
        with (Path(data) / f"{split}.csv").open(newline="", encoding="utf-8") as stream:
            return [(row["text"], row["category"]) for row in csv.DictReader(stream)]

    train, test = read("train"), read("test")
    test_keys = {normalize(text) for text, _ in test}
    train = [pair for pair in train if normalize(pair[0]) not in test_keys]
    Random(0).shuffle(train)
    Random(1).shuffle(test)
    records = [Record(*pair) for pair in train]
    encoder = LocalEncoder(model, cache=cache)
    encoder.prepare([row.normalized_input for row in records])
    vectors = encoder._cache
    plans = _TrainingPlans()
    for expected in fixture["seeds"]:
        encoder._cache = vectors
        policy = compile_step(
            "banking77-golden",
            records,
            target_error=expected["epsilon"],
            seed=expected["seed"],
            shadow_rate=0,
            fallback=lambda _: "fallback",
            _prepared_encoder=encoder,
            _training_plans=plans,
        )
        actual_json = json.dumps(_certification(policy.report), sort_keys=True, allow_nan=False)
        expected_json = json.dumps(expected["certification"], sort_keys=True, allow_nan=False)
        assert actual_json.encode() == expected_json.encode()
        encoder.finish()
        results = policy.route_batch([text for text, _ in test])
        assert dict(Counter(result.tier for result in results)) == expected["test_tiers"]
        assert (
            sum(
                result.tier != "fallback" and result.answer != label
                for result, (_, label) in zip(results, test, strict=True)
            )
            == expected["test_errors"]
        )
