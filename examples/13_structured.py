"""Compile finite intent/priority/needs-human fields with a joint certificate.
Cost: $0, fake JSON teacher. Runtime: normally <60s.
"""

import json

from _bootstrap import sd

SCHEMA = dict(
    type="object",
    properties=dict(
        intent=dict(enum=["refund", "shipping", "bug"]),
        priority=dict(enum=["normal", "high"]),
        needs_human=dict(type="boolean"),
    ),
    required=["intent", "priority", "needs_human"],
    additionalProperties=False,
)


def teacher(text):
    label = next((y for y in ("refund", "shipping", "bug") if y in text), "bug")
    urgent = "urgent" in text
    return json.dumps(
        dict(intent=label, priority="high" if urgent else "normal", needs_human=urgent)
    )


def main():
    pairs = [
        (text, teacher(text))
        for label in ("refund", "shipping", "bug")
        for urgency in ("routine", "urgent")
        for i in range(1000)
        for text in [f"{urgency} {label} ticket reference {i}"]
    ]
    compiled = sd.compile_step(
        name="structured",
        records=pairs,
        fallback=teacher,
        output_schema=SCHEMA,
        certification="joint",
        target_error=0.02,
        shadow_rate=0,
        seed=0,
    )
    probe = "urgent refund ticket reference 12"
    result = compiled.route(probe)
    assert json.loads(result.answer) == json.loads(teacher(probe))
    assert result.tier != "fallback"
    print(compiled.report.to_markdown())
    print("Joint finite JSON output routed locally; no per-field risk claim implied. API $0.")


if __name__ == "__main__":
    main()
