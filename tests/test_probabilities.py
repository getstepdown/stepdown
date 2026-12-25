import json
import math
import random

import numpy as np
import pytest

import stepdown as sd
from stepdown.cli import main
from stepdown.diagnosis import balance_warning
from stepdown.probabilities import KEY, read, strip, training_targets
from stepdown.store import Record
from stepdown.tiers.model import LocalModel


def rows(n=600, seed=0, probabilities=True):
    rng = random.Random(seed)
    words = {"billing": ["refund", "invoice"], "shipping": ["parcel", "tracking"]}
    result = []
    for index in range(n):
        label = rng.choice(sorted(words))
        other = "shipping" if label == "billing" else "billing"
        text = f"{rng.choice(words[label])} question {rng.randrange(200)}"
        meta = {KEY: {label: 0.9, other: 0.1}} if probabilities else {}
        result.append(Record(text, label, str(index), meta=meta))
    return result


def test_answer_is_a_string_and_is_logged_with_probabilities(tmp_path):
    answer = sd.Answer("billing", {"billing": 0.8, "shipping": 0.2})
    step = sd.Step("t", lambda text: answer, store=tmp_path / "log.jsonl")
    assert step("refund") == "billing"
    step.record([("parcel", "shipping"), ("invoice", answer)])
    logged = list(step.store)
    assert [read(row) for row in logged] == [answer.probabilities, None, answer.probabilities]
    assert type(logged[0].output) is str
    assert json.loads((tmp_path / "log.jsonl").read_text().splitlines()[0])["output"] == "billing"


@pytest.mark.parametrize(
    "bad", [{"a": -0.1}, {"a": math.nan}, {"a": 0.9, "b": 0.9}, {"a": "x"}, {"a": True}, [1]]
)
def test_invalid_probabilities_are_rejected(bad):
    with pytest.raises(ValueError):
        sd.Answer("a", bad)


def test_top_logprobs_map_to_labels():
    top = {" Bill": math.log(0.6), "bill": math.log(0.1), "ship": math.log(0.2), "zzz": -1.0}
    result = sd.from_top_logprobs(top, ["billing", "shipping"])
    assert result == pytest.approx({"billing": 0.7 / 0.9, "shipping": 0.2 / 0.9})
    assert sd.from_top_logprobs({"zzz": -1.0}, ["billing"]) == {}
    with pytest.raises(ValueError, match="several labels"):
        sd.from_top_logprobs({"card": -0.1}, ["card_lost", "card_stolen"])


def test_targets_sum_to_one_per_row_and_keep_every_label():
    log = [
        Record("a", "x", "", meta={KEY: {"x": 0.6, "y": 0.396, "gone": 0.004}}),
        Record("b", "y", ""),
        Record("c", "z", "", meta={KEY: {"x": 1.0}}),
    ]
    index, labels, weight = training_targets(log)
    assert set(labels) == {"x", "y", "z"}
    totals = np.bincount(index, weights=weight)
    assert totals[:2] == pytest.approx([1, 1])
    assert training_targets(strip(log)) is None


def test_certain_probabilities_reproduce_the_answer_trained_model():
    log = rows()
    sure = [Record(r.input, r.output, r.ts, meta={KEY: {r.output: 1.0}}) for r in log]
    plain, soft = LocalModel.fit(strip(log), 0), LocalModel.fit(sure, 0)
    matrix = plain.transform([r.normalized_input for r in log])
    assert soft.predict_proba(matrix) == pytest.approx(plain.predict_proba(matrix), abs=0.05)


def test_certificate_counts_answers_not_probabilities():
    """Probabilities that contradict every answer must not produce a certificate."""
    swap = {"billing": "shipping", "shipping": "billing"}
    log = [Record(r.input, r.output, r.ts, meta={KEY: {swap[r.output]: 1.0}}) for r in rows(2000)]
    compiled = sd.compile_step("t", log, target_error=0.05, shadow_rate=0)
    assert compiled.report.tiers["model"].accepted == 0


def test_compile_reports_and_can_ignore_probabilities():
    log = rows(1500)
    used = sd.compile_step("t", log, target_error=0.05, shadow_rate=0)
    ignored = sd.compile_step("t", log, target_error=0.05, shadow_rate=0, use_probabilities=False)
    plain = sd.compile_step("t", strip(log), target_error=0.05, shadow_rate=0)
    assert any("label probabilities" in item for item in used.report.warnings)
    assert ignored.report == plain.report
    assert ignored._data_hash == plain._data_hash != used._data_hash


def test_balance_warning_only_for_capped_logs():
    capped = [f"l{i}" for i in range(8) for _ in range(50)] + ["rare"] * 7
    assert "class-balanced" in balance_warning(capped)
    rng = random.Random(0)
    assert balance_warning([f"l{rng.randrange(8)}" for _ in range(4000)]) is None
    assert balance_warning(["a"] * 50 + ["b"] * 50) is None


def test_diagnosis_points_at_the_unsure_quarter():
    rng = random.Random(1)
    log = []
    for index in range(1200):
        if index % 4:
            label = rng.choice(["a", "b"])
            text, sure = f"{'alpha' if label == 'a' else 'beta'} {rng.randrange(99)}", 0.99
        else:
            label, text, sure = rng.choice(["a", "b"]), f"gamma {rng.randrange(99)}", 0.55
        other = "b" if label == "a" else "a"
        log.append(Record(text, label, "", meta={KEY: {label: sure, other: 1 - sure}}))
    result = sd.diagnose_log(log, target_error=0.03)
    assert result.disagreement_by_certainty[-1] > 0.3 > 10 * result.disagreement_by_certainty[0]
    assert any("unsure" in item for item in result.findings)
    assert 0.6 < result.optimistic_coverage < 0.9
    with pytest.raises(sd.NotEnoughData):
        sd.diagnose_log(log[:50])


def test_why_command(tmp_path, capsys):
    path = tmp_path / "log.jsonl"
    sd.JsonlStore(path).extend(rows())
    assert main(["why", str(path), "--target-error", "0.05"]) == 0
    assert "What to do" in capsys.readouterr().out
    assert main(["why", str(path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["rows"] == 600
