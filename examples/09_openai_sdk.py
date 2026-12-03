"""Wrap documented OpenAI Responses structured outputs with Step; mock-only.
Cost: $0. Runtime: typically <10s. Official SDK is optional; never creates a client.
"""

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from _bootstrap import fake_teacher, pairs, sd


def classifier(client, model):
    from benchmarks.teachers.openai import OpenAITeacher

    teacher = OpenAITeacher(["refund", "shipping", "bug", "other"], model_id=model, client=client)
    return lambda text: teacher.label([text], teacher.label_set)[0]


def main():
    client = Mock()
    client.responses.create.side_effect = lambda **kwargs: SimpleNamespace(
        status="completed",
        output=[],
        output_text=json.dumps(dict(label=fake_teacher(kwargs["input"][-1]["content"]))),
    )
    with tempfile.TemporaryDirectory() as directory:
        step = sd.Step(
            "openai-mock",
            classifier(client, "explicit-mocked-model"),
            store=Path(directory) / "log.jsonl",
        )
        assert step("refund ticket please") == "refund"
        step.record(pairs())
        c = step.compile(target_error=0.02, shadow_rate=0, seed=0)
        assert c.route("shipping ticket status").tier != "fallback"
        print("Mock OpenAI SDK → Step → certified local route. API $0.")


if __name__ == "__main__":
    main()
