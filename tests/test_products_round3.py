"""Offline, opt-in golden replay of the reviewed missing-sibling holdouts."""

import importlib.util
import json
import os
from pathlib import Path

import pytest


def test_missing_sibling_model_leak_golden():
    cache = os.environ.get("STEPDOWN_PRODUCTS_EMBEDDING_CACHE")
    model = os.environ.get("STEPDOWN_BANKING77_EMBEDDING_DIR")
    if not cache or not model or not os.environ.get("STEPDOWN_DATA_DIR"):
        pytest.skip("Set cached products data, frozen embeddings and local encoder paths.")
    root = Path(__file__).parents[1]
    spec = importlib.util.spec_from_file_location(
        "holdouts", root / "reviews/sim/products-familiarity/verify_pr44_holdouts.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fixture = json.loads((root / "tests/fixtures/products_round3.json").read_text())
    for expected in fixture["after"]:
        actual = module.one((model, cache, expected["seed"], expected["epsilon"]))
        assert {key: actual[key] for key in expected} == expected
        assert actual["tiers"].get("model", 0) == 0
