"""Rechecking an artifact after the prompt or the model changed."""

import json
import random

import pytest

import stepdown as sd
from stepdown.calibrate import clopper_pearson_upper
from stepdown.cli import main

ROWS = [
    (f"{word} request {i}", label)
    for i in range(400)
    for word, label in (("refund", "billing"), ("package", "shipping"))
]


@pytest.fixture(scope="module")
def compiled():
    return sd.compile_step("tickets", ROWS, target_error=0.05, shadow_rate=0)


def fresh(n, wrong, start=5000):
    """New requests that the artifact answers locally, `wrong` of them with a new LLM answer."""
    pairs = []
    for i in range(n):
        word, label = (("refund", "billing"), ("package", "shipping"))[i % 2]
        pairs.append((f"{word} request {start + i}", "other" if i < wrong else label))
    return pairs


@pytest.mark.parametrize(
    "n, wrong, verdict", [(400, 2, "holds"), (400, 60, "broken"), (40, 0, "unclear")]
)
def test_verdicts(compiled, n, wrong, verdict):
    result = sd.recheck(compiled, fresh(n, wrong))
    assert (result.verdict, result.local, result.disagreements) == (verdict, n, wrong)
    assert result.target_error == 0.05 and result.confidence == 0.95
    assert result.lower_bound <= wrong / n <= result.upper_bound
    assert result.to_text().lower().startswith(verdict)
    json.dumps(result.to_dict())


def test_requests_for_the_llm_do_not_count(compiled):
    pairs = [*fresh(100, 0), *((f"unrelated words {i}", "other") for i in range(50))]
    result = sd.recheck(compiled, pairs)
    assert (result.requests, result.local, result.disagreements) == (150, 100, 0)
    assert result.verdict == "holds"


def test_more_local_is_the_exact_number_still_needed(compiled):
    result = sd.recheck(compiled, fresh(40, 0))
    assert result.more_local == 19  # 59 answers without an error pass at 5% and 95%
    assert clopper_pearson_upper(0, 59, 0.05) <= 0.05 < clopper_pearson_upper(0, 58, 0.05)
    over = sd.recheck(compiled, fresh(40, 3))
    assert over.verdict == "unclear" and over.more_local is None
    assert "over budget" in over.to_text()


def test_differences_are_listed(compiled):
    result = sd.recheck(compiled, fresh(100, 5))
    assert result.changes == [("billing", "other", 3), ("shipping", "other", 2)]
    assert "billing -> other: 3" in result.to_text()


def test_budget_can_be_overridden_and_is_checked(compiled):
    assert sd.recheck(compiled, fresh(400, 10), target_error=0.001).verdict == "broken"
    with pytest.raises(ValueError, match="between 0 and 1"):
        sd.recheck(compiled, fresh(10, 0), target_error=0)
    with pytest.raises(ValueError, match="no requests"):
        sd.recheck(compiled, [])


def test_no_local_answers_is_unclear(compiled):
    result = sd.recheck(compiled, [("unrelated words", "other")])
    assert (result.verdict, result.local, result.disagreement) == ("unclear", 0, None)
    assert "0 of 1 requests" in result.to_text()


def test_false_pass_rate_stays_below_delta(compiled):
    """At a true rate just above budget, "holds" may appear in at most 5% of samples."""
    rng = random.Random(0)
    passes = 0
    for _ in range(300):
        wrong = sum(rng.random() < 0.0501 for _ in range(300))
        passes += clopper_pearson_upper(wrong, 300, 0.05) <= 0.05
    assert passes <= 24  # 5% of 300 plus about two and a half standard errors


def test_command_line(compiled, tmp_path, capsys):
    compiled.save(tmp_path / "artifact")
    data = tmp_path / "new.csv"
    command = ["recheck", str(tmp_path / "artifact"), "--data", str(data)]
    for n, wrong, code in ((400, 2, 0), (400, 60, 1), (40, 0, 1)):
        rows = "\n".join(f"{text},{label}" for text, label in fresh(n, wrong))
        data.write_text("text,label\n" + rows + "\n")
        assert main(command) == code
    assert "more local answers" in capsys.readouterr().out
    assert main([*command, "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["verdict"] == "unclear"
