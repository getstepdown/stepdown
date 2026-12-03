"""Generate our own synthetic log text; no dataset text or real customer logs.

Fixture schemas are minimal subsets, linked in README. They are not a universal
SDK export format. --count expands examples locally without committing raw logs.
"""

import argparse
import json
import uuid
from pathlib import Path

FORMATS = ("openai", "anthropic", "langfuse", "langsmith", "otel", "native")


def records(kind, count=12):
    rows = []
    for i in range(count):
        label = ("refund", "shipping", "bug")[i % 3]
        text = f"{label} ticket reference {i}"
        system = "ticket-v2" if i == 1 else "ticket-v1"
        answer = (
            json.dumps({"label": label}) if i % 7 == 4 else label.upper() if i % 7 == 5 else label
        )
        messages = [dict(role="system", content=system), dict(role="user", content=text)]
        if kind == "openai":
            row = dict(
                messages=messages,
                model="synthetic-fixture",
                response=dict(
                    choices=[
                        dict(message=dict(role="assistant", content=answer), finish_reason="stop")
                    ]
                ),
            )
            if i == 2:
                row["response"]["choices"][0]["message"] = dict(
                    role="assistant", content=None, refusal="synthetic refusal"
                )
            if i == 3:
                row["messages"] = []
        elif kind == "anthropic":
            row = dict(
                request=dict(model="synthetic-fixture", system=system, messages=[messages[-1]]),
                response=dict(content=[dict(type="text", text=answer)], stop_reason="end_turn"),
            )
            if i == 2:
                row["response"]["stop_reason"] = "refusal"
            if i == 3:
                row["request"]["messages"] = []
            if i == 6:
                row["response"]["content"] = [
                    dict(type="tool_use", id="fixture-tool", name="route", input={})
                ]
        elif kind == "langfuse":
            row = dict(
                id=f"observation-{i}",
                type="GENERATION",
                name=system,
                model="synthetic-fixture",
                input=messages,
                output=answer,
            )
            if i == 2:
                row["output"] = None
            if i == 3:
                row.pop("input")
        elif kind == "langsmith":
            row = dict(
                id=str(uuid.UUID(int=i + 1)),
                start_time="2026-11-24T00:00:00Z",
                end_time="2026-11-24T00:00:01Z",
                name=system,
                run_type="llm",
                inputs=dict(messages=messages),
                outputs=dict(output=answer),
                extra=dict(metadata=dict(model="synthetic-fixture")),
            )
            if i == 2:
                row["error"] = "synthetic refusal"
                row["outputs"] = None
            if i == 3:
                row["inputs"] = {}
        elif kind == "otel":
            row = dict(
                name="chat synthetic-fixture",
                traceId=f"{i + 1:032x}",
                spanId=f"{i + 1:016x}",
                attributes=[
                    dict(
                        key="gen_ai.input.messages",
                        value=dict(
                            stringValue=json.dumps(
                                [
                                    dict(
                                        role=m["role"],
                                        parts=[dict(type="text", content=m["content"])],
                                    )
                                    for m in messages
                                ]
                            )
                        ),
                    ),
                    dict(
                        key="gen_ai.output.messages",
                        value=dict(
                            stringValue=json.dumps(
                                [dict(role="assistant", parts=[dict(type="text", content=answer)])]
                            )
                        ),
                    ),
                    dict(key="gen_ai.request.model", value=dict(stringValue="synthetic-fixture")),
                ],
            )
            if i in (2, 3):
                row["attributes"] = []
        else:
            row = dict(
                input=text, output=answer, teacher="synthetic-fixture", meta=dict(system=system)
            )
            if i == 2:
                row["output"] = None
            if i == 3:
                row.pop("input")
        rows.append(row)
    rows.append(rows[0])
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path(__file__).parent)
    p.add_argument("--count", type=int, default=12)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for kind in FORMATS:
        (a.out / (kind + ".jsonl")).write_text(
            "".join(json.dumps(row) + "\n" for row in records(kind, a.count))
        )


if __name__ == "__main__":
    main()
