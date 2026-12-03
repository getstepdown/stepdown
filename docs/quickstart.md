# From checkout to a compiled step

Use Python 3.10 or later in a clean virtual environment. The commands below
use the tested Python 3.11 executable; a system `python3` may be older. This synthetic example
needs only the library; benchmark plotting/provider mocks use the separate bench
extra. No key, model download or network inference is needed.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python examples/01_quickstart.py
```

The example wraps a fake teacher, records its outputs, compiles at a 2%
disagreement budget and asserts a certified local answer and save/load round trip.
This is plumbing, **dev only**, not a general accuracy or savings claim.
The same complete sequence is:

```python
import tempfile
from pathlib import Path
import stepdown as sd

def teacher(text):
    return next((y for y in ("refund", "shipping", "bug") if y in text), "other")

with tempfile.TemporaryDirectory() as directory:
    step = sd.Step("tickets", teacher, store=Path(directory) / "logs.jsonl")
    step.record([(f"{y} ticket reference {i}", y)
                 for y in ("refund", "shipping", "bug") for i in range(600)])
    compiled = step.compile(target_error=0.02, confidence=0.95,
                            shadow_rate=0, seed=0)
    result = compiled.route("shipping ticket status")
    assert result.answer == "shipping" and result.tier != "fallback"
    print(compiled.report.to_markdown())
    artifact = Path(directory) / "artifact"
    compiled.save(artifact)
    restored = sd.load(artifact, fallback=teacher)
    assert restored("refund ticket status") == "refund"
```

Replace synthetic pairs with representative calls from **one** model/prompt/task.
For a native input/output JSONL file, use
`python examples/03_import_logs.py your-export.jsonl`; read [audit preparation](audit.md)
for other export formats. Redact sensitive fields before recording. Keep future
preprocessing consistent and inspect disabled tiers, accepted counts and bounds
before deployment. Low coverage may be the correct answer at a tight budget.

The budget controls conditional disagreement with the teacher, not the teacher's
accuracy. It assumes independent requests from the same distribution; retries,
sessions and drift need separate evaluation. See [guarantee](guarantee.md),
[choosing epsilon](choosing-epsilon.md) and [limitations](limitations.md).
Paid provider execution remains disabled. Stronger local weights are a separate,
explicit setup with a measured quality gate; see the benchmark local-teacher guide.
