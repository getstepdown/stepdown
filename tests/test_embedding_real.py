"""Run the real encoder end to end. Skipped unless `stepdown download-model` was run."""

import random

import numpy as np
import pytest

from stepdown import Record, compile_step, load
from stepdown.config import BGE_CHECKSUMS
from stepdown.models import model_directory
from stepdown.tiers.embedding import LocalEncoder

pytestmark = pytest.mark.skipif(
    not all((model_directory() / name).is_file() for name in BGE_CHECKSUMS),
    reason="embedding model not downloaded",
)


def test_encoder_ranks_paraphrases_first():
    card, stolen, weather = LocalEncoder("bge-small").encode(
        ["my card was stolen", "someone took my bank card", "what is the weather today"]
    )
    assert np.linalg.norm(card) == pytest.approx(1, abs=1e-5)
    assert card @ stolen > card @ weather + 0.2


def test_compile_save_and_load_with_the_real_encoder(tmp_path):
    draw = random.Random(0)
    parts = {
        "refund": ["I want my money back", "please refund this order", "return the payment"],
        "delivery": ["where is my parcel", "the package has not arrived", "track my shipment"],
        "login": ["I cannot sign in", "reset my password", "my account is locked"],
    }
    rows = [
        Record(f"{draw.choice(texts)} for ticket {index}", label)
        for index in range(1500)
        for label, texts in [draw.choice(list(parts.items()))]
    ]
    compiled = compile_step(
        "tickets", rows, target_error=0.05, shadow_rate=0, embedding_model="bge-small"
    )
    assert compiled.report.model_backend == "tfidf+bge"
    assert compiled.report.coverage > 0.5
    compiled.save(tmp_path / "tickets")
    restored = load(tmp_path / "tickets", fallback=lambda _: "teacher")
    query = "please refund this order for ticket 99999"
    assert restored.route(query).answer == compiled.route(query).answer == "refund"
