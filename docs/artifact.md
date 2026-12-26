# Compiled artifact contract

`compiled.save(directory)` writes one self-contained folder:

| File | What it holds |
|---|---|
| `manifest.json` | Versions, budgets, thresholds, labels, per-route counts and bounds, and a SHA-256 for every other file. |
| `rules.py` | The exact-match table and phrase rules, as readable Python. The loader reads it as data and never runs it. |
| `model.json`, `model.npz` | The classifier: vocabulary, coefficients and feature weights as JSON and numeric arrays. |
| `novelty.npz` | Reference vectors for the novelty check. |
| `REPORT.md` | The compile report. |
| `embedding/` | `model.onnx`, `tokenizer.json` and the MIT license text, when an embedding model is certified. |

The report explains coverage, calibration, warnings and disabled routes.
`stepdown inspect build/ticket-intent` prints the checked manifest.

```python
compiled.save("build/ticket-intent")
restored = sd.load("build/ticket-intent", fallback=teacher)
```

## What loading checks

* The format version, the Unicode data version and, when a model is enabled, the
  scikit-learn version. A mismatch raises `sd.ArtifactVersionError`.
* The SHA-256 of every file, and the pinned digests of the embedding model.
* That `rules.py` has the exact shape Stepdown generates.

Formats 2 to 5 hold only JSON and numeric arrays, so loading them runs no code from
the folder. Format 1, from before 0.1.0, used Joblib, which can execute code. It
needs an explicit `legacy_joblib=True`; recompile instead if you can.

Checksums catch a damaged file. They do not prove who made it, because whoever
changes a file can also change the manifest. To prove origin,
[sign the artifact](reference.md#api) with `stepdown sign` and load it with
`verify_key`.

## In review and in git

Rules, manifest and report can be read and compared in a review; the numeric
files cannot. Keep the previous artifact and its dependency versions so that you
can roll back. Artifacts contain normalised inputs from your logs, so check them
before you commit one. See [Security and data](security.md).
